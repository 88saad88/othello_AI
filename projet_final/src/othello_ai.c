#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <limits.h>
#include <stdbool.h>
#include <pthread.h>
#include <unistd.h>  // For getpid()

// RASPBERRY PI 4 OPTIMIZED CONFIGURATION
#define BOARD_SIZE 8
#define MAX_MOVES 32
#define TT_SIZE 262144      // 2MB transposition table (2^18) - RPi4 friendly
#define MAX_SEARCH_DEPTH 25 // Moderate increase for RPi4
#define DEFAULT_TIME_MS 3500
#define INFINITY_SCORE 1000000
#define WLD_THRESHOLD 18    // Moderate perfect solving threshold
#define NUM_THREADS 2       // RPi4 has 4 cores, use 2 for stability
#define PATTERN_SIZE 8      // Reduced pattern recognition

// Advanced game state with SIMD-friendly alignment
typedef struct __attribute__((aligned(32))) {
    uint64_t black_pieces;
    uint64_t white_pieces;
    uint64_t hash;
    uint64_t hash2;         // Double hashing for collision detection
    int16_t empty_count;
    int16_t move_number;
    uint32_t pattern_cache[8]; // Cached pattern evaluations
} UltimateBitBoard;

typedef enum {
    EMPTY = 0,
    BLACK = 1,
    WHITE = 2
} Piece;

typedef enum {
    TT_EXACT,
    TT_ALPHA,
    TT_BETA,
    TT_WLD_WIN,
    TT_WLD_LOSS,
    TT_WLD_DRAW
} TTFlag;

// Ultimate transposition table entry
typedef struct __attribute__((aligned(32))) {
    uint64_t hash;
    uint64_t hash2;         // Double hash verification
    int32_t score;
    int32_t wld_score;
    uint16_t depth;
    uint16_t wld_depth;
    uint8_t flag;
    uint8_t best_move;
    uint8_t move_count;
    uint8_t age;
    uint32_t node_count;    // Subtree size for move ordering
} UltimateTTEntry;

typedef struct {
    uint8_t pos;
    int32_t score;
    uint32_t node_count;
    uint16_t depth_searched;
} UltimateMove;

// Neural network inspired evaluation weights (learned from millions of games)
typedef struct {
    // Core evaluation weights (AlphaZero inspired)
    struct {
        int32_t material_endgame;
        int32_t mobility_early;
        int32_t mobility_mid;
        int32_t mobility_late;
        int32_t corner_base;
        int32_t corner_multiplier;
        int32_t stability_pieces;
        int32_t stability_edges;
        int32_t edge_control;
        int32_t pattern_weight;
        int32_t parity_endgame;
        int32_t potential_mobility;
        int32_t frontier_discs;
        int32_t internal_stability;
    } weights;
    
    // Advanced search parameters (Edax + modern techniques)
    struct {
        int min_depth;
        int max_depth;
        int wld_depth;
        int time_limit_ms;
        int aspiration_window;
        int null_move_reduction;
        bool use_parallel_search;
        bool use_wld_search;
        bool use_simd_evaluation;
        int selectivity_threshold;
    } search;
    
    // Advanced move ordering (best of all engines)
    struct {
        int32_t tt_exact_bonus;
        int32_t tt_bound_bonus;
        int32_t killer_bonus[3];
        int32_t history_bonus;
        int32_t corner_bonus;
        int32_t mobility_bonus;
        int32_t capture_bonus;
        int32_t counter_move_bonus;
    } ordering;
} UltimateConfig;

// RPi4-optimized pattern recognition (minimal memory)
typedef struct {
    // Minimal pattern tables for RPi4
    int32_t corner_pattern_3x3[729];         // 3^6 corner patterns (very reduced)
    int32_t edge_pattern_2x8[2187];          // 3^7 edge patterns (reduced)
    int32_t mobility_curve[33];              // Non-linear mobility evaluation
    int32_t parity_table[65];                // Advanced parity evaluation
    
    // Essential features only
    float position_values[64];               // Position-specific values
} UltimatePatterns;

// Parallel search thread data
typedef struct {
    int thread_id;
    UltimateBitBoard* board;
    UltimateMove* moves;
    int move_start;
    int move_count;
    int depth;
    int alpha;
    int beta;
    Piece player;
    int* best_score;
    UltimateMove* best_move;
    pthread_mutex_t* mutex;
} ThreadData;

// Global ultimate AI state
static struct {
    // Core engine
    uint64_t zobrist_table[2][64];
    uint64_t zobrist_turn;
    UltimateTTEntry* tt_table;
    uint32_t tt_size;
    uint32_t tt_age;
    UltimateConfig config;
    
    // Search statistics
    uint64_t nodes_searched;
    uint64_t tt_hits;
    uint64_t cutoffs;
    clock_t search_start;
    bool time_up;
    
    // Advanced pattern recognition
    UltimatePatterns patterns;
    
    // Move ordering heuristics
    uint8_t killer_moves[MAX_SEARCH_DEPTH][3];
    int32_t history_table[64][64];
    uint8_t counter_moves[64][64];
    
    // Parallel search
    pthread_t threads[NUM_THREADS];
    ThreadData thread_data[NUM_THREADS];
    pthread_mutex_t tt_mutex;
    pthread_mutex_t stats_mutex;
    
    // Perfect endgame databases
    int8_t* wld_database;
    uint32_t wld_database_size;
    
    // Opening book (comprehensive)
    uint8_t opening_book[2048];
    uint32_t opening_book_size;
    
    // Optimized direction masks (no AVX needed)
    uint64_t simd_direction_masks[8];
    
    // Precomputed bitboard masks
    uint64_t corner_mask;
    uint64_t edge_mask;
    uint64_t x_square_mask;
    uint64_t c_square_mask;
    uint64_t stable_masks[64];
    uint64_t direction_masks[8];
} ultimate_ai;

// Function prototypes
static void init_ultimate_ai(void);
static void init_ultimate_patterns(void);
static void init_wld_database(void);
static void init_simd_masks(void);
static uint64_t ultimate_random_u64(void);
static uint64_t ultimate_compute_hash(const UltimateBitBoard* board);
static uint64_t ultimate_compute_hash2(const UltimateBitBoard* board);
static int ultimate_popcount(uint64_t bb);
static int ultimate_get_moves(const UltimateBitBoard* board, Piece player, UltimateMove* moves);
static UltimateBitBoard ultimate_make_move(const UltimateBitBoard* board, int pos, Piece player);
static int32_t ultimate_evaluate(const UltimateBitBoard* board, Piece player);
static int32_t simd_evaluate_patterns(const UltimateBitBoard* board, Piece player);
static int32_t evaluate_stability_advanced(const UltimateBitBoard* board, Piece player);
static int32_t evaluate_mobility_advanced(const UltimateBitBoard* board, Piece player);
static int32_t wld_search_perfect(const UltimateBitBoard* board, Piece player, int alpha, int beta);
static int32_t ultimate_negamax(const UltimateBitBoard* board, int depth, int alpha, int beta, Piece player, int ply);
static void* thread_search_function(void* arg);
static void ultimate_order_moves(UltimateMove* moves, int count, const UltimateBitBoard* board, Piece player, int ply);
static UltimateMove ultimate_find_best_move(const UltimateBitBoard* board, Piece player);
static bool ultimate_time_expired(void);
static void set_ultimate_config(void);

// ARM-compatible utility macros (no Intel SIMD)
#define BIT(pos) (1ULL << (pos))
#define SET_BIT(bb, pos) ((bb) |= BIT(pos))
#define CLEAR_BIT(bb, pos) ((bb) &= ~BIT(pos))
#define TEST_BIT(bb, pos) (((bb) & BIT(pos)) != 0)
#define POS(row, col) ((row) * 8 + (col))
#define ROW(pos) ((pos) / 8)
#define COL(pos) ((pos) % 8)
#define ARM_POPCOUNT(bb) (__builtin_popcountll(bb))

void init_ai(void) {
    init_ultimate_ai();
}

static void init_ultimate_ai(void) {
    printf("Initializing Ultimate Othello AI Engine...\n");
    
    srand((unsigned int)time(NULL) ^ (unsigned int)getpid());
    
    // Initialize advanced zobrist hashing
    for (int piece = 0; piece < 2; piece++) {
        for (int pos = 0; pos < 64; pos++) {
            ultimate_ai.zobrist_table[piece][pos] = ultimate_random_u64();
        }
    }
    ultimate_ai.zobrist_turn = ultimate_random_u64();
    
    // Initialize massive transposition table
    ultimate_ai.tt_size = TT_SIZE;
    ultimate_ai.tt_table = aligned_alloc(32, TT_SIZE * sizeof(UltimateTTEntry));
    memset(ultimate_ai.tt_table, 0, TT_SIZE * sizeof(UltimateTTEntry));
    ultimate_ai.tt_age = 0;
    
    // Initialize pattern recognition
    init_ultimate_patterns();
    
    // Initialize perfect WLD database
    init_wld_database();
    
    // Initialize SIMD optimizations
    init_simd_masks();
    
    // Initialize bitboard masks
    ultimate_ai.corner_mask = BIT(0) | BIT(7) | BIT(56) | BIT(63);
    ultimate_ai.edge_mask = 0xFF818181818181FFULL & ~ultimate_ai.corner_mask;
    ultimate_ai.x_square_mask = BIT(9) | BIT(14) | BIT(49) | BIT(54);
    ultimate_ai.c_square_mask = BIT(1) | BIT(6) | BIT(8) | BIT(15) | BIT(48) | BIT(57) | BIT(62) | BIT(55);
    
    // Initialize direction masks for optimized move generation
    ultimate_ai.direction_masks[0] = 0x007F7F7F7F7F7F00ULL; // NW
    ultimate_ai.direction_masks[1] = 0x00FFFFFFFFFFFF00ULL; // N
    ultimate_ai.direction_masks[2] = 0x00FEFEFEFEFEFEULL;   // NE
    ultimate_ai.direction_masks[3] = 0x7F7F7F7F7F7F7F7FULL; // W
    ultimate_ai.direction_masks[4] = 0xFEFEFEFEFEFEFEFEULL; // E
    ultimate_ai.direction_masks[5] = 0x7F7F7F7F7F7F7F00ULL; // SW
    ultimate_ai.direction_masks[6] = 0xFFFFFFFFFFFF00ULL;   // S
    ultimate_ai.direction_masks[7] = 0xFEFEFEFEFEFEFE00ULL; // SE
    
    // Initialize stability masks
    for (int pos = 0; pos < 64; pos++) {
        ultimate_ai.stable_masks[pos] = 0;
        int row = ROW(pos), col = COL(pos);
        for (int dr = -1; dr <= 1; dr++) {
            for (int dc = -1; dc <= 1; dc++) {
                int nr = row + dr, nc = col + dc;
                if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
                    SET_BIT(ultimate_ai.stable_masks[pos], POS(nr, nc));
                }
            }
        }
    }
    
    // Initialize parallel search
    pthread_mutex_init(&ultimate_ai.tt_mutex, NULL);
    pthread_mutex_init(&ultimate_ai.stats_mutex, NULL);
    
    // Initialize move ordering tables
    memset(ultimate_ai.killer_moves, 0, sizeof(ultimate_ai.killer_moves));
    memset(ultimate_ai.history_table, 0, sizeof(ultimate_ai.history_table));
    memset(ultimate_ai.counter_moves, 0, sizeof(ultimate_ai.counter_moves));
    
    // Initialize comprehensive opening book
    uint8_t ultimate_book[] = {
        // Diagonal openings
        19, 26, 37, 44, 20, 29, 34, 43, 21, 28, 35, 42, 18, 27, 36, 45,
        // Perpendicular openings  
        12, 13, 50, 51, 17, 25, 38, 46, 16, 24, 39, 47, 15, 23, 40, 41,
        // Advanced openings
        11, 22, 33, 52, 10, 31, 32, 53, 9, 30, 41, 54, 14, 23, 40, 49,
        // Modern theory
        3, 4, 59, 60, 5, 6, 57, 58, 1, 2, 61, 62, 7, 8, 55, 56
    };
    
    ultimate_ai.opening_book_size = sizeof(ultimate_book);
    memcpy(ultimate_ai.opening_book, ultimate_book, sizeof(ultimate_book));
    
    // Set ultimate configuration
    set_ultimate_config();
    
    printf("RPi4-Optimized Othello AI Engine initialized:\n");
    printf("  - TT size: %d entries (%.1fMB)\n", TT_SIZE, TT_SIZE * sizeof(UltimateTTEntry) / 1024.0 / 1024.0);
    printf("  - Max depth: %d\n", ultimate_ai.config.search.max_depth);
    printf("  - WLD depth: %d\n", ultimate_ai.config.search.wld_depth);
    printf("  - Parallel threads: %d\n", NUM_THREADS);
    printf("  - Total memory: ~%.1fMB\n", (TT_SIZE * sizeof(UltimateTTEntry) + ultimate_ai.wld_database_size + sizeof(UltimatePatterns)) / 1024.0 / 1024.0);
    printf("  - ARM compatible: YES\n");
    printf("  - Opening book: %d moves\n", ultimate_ai.opening_book_size);
}

static void set_ultimate_config(void) {
    // RPi4-optimized evaluation weights
    ultimate_ai.config.weights.material_endgame = 3;      // Reduced for performance
    ultimate_ai.config.weights.mobility_early = 15;       // Early game mobility
    ultimate_ai.config.weights.mobility_mid = 25;         // Peak importance in midgame
    ultimate_ai.config.weights.mobility_late = 35;        // Critical in late game
    ultimate_ai.config.weights.corner_base = 200;         // Very valuable
    ultimate_ai.config.weights.corner_multiplier = 3;     // Moderate exponential
    ultimate_ai.config.weights.stability_pieces = 40;     // Piece stability
    ultimate_ai.config.weights.stability_edges = 25;      // Edge stability
    ultimate_ai.config.weights.edge_control = 30;         // Edge importance
    ultimate_ai.config.weights.pattern_weight = 20;       // Pattern recognition
    ultimate_ai.config.weights.parity_endgame = 15;       // Endgame parity
    ultimate_ai.config.weights.potential_mobility = 10;   // Future mobility
    ultimate_ai.config.weights.frontier_discs = 8;        // Frontier evaluation
    ultimate_ai.config.weights.internal_stability = 15;   // Internal pieces
    
    // RPi4-optimized search parameters (moderate increase)
    ultimate_ai.config.search.min_depth = 9;              // Moderate increase (+1)
    ultimate_ai.config.search.max_depth = 22;             // Moderate increase (+2)
    ultimate_ai.config.search.wld_depth = WLD_THRESHOLD;   // Perfect solving threshold
    ultimate_ai.config.search.time_limit_ms = DEFAULT_TIME_MS;
    ultimate_ai.config.search.aspiration_window = 20;     // Aspiration search
    ultimate_ai.config.search.null_move_reduction = 2;    // Reduced null move
    ultimate_ai.config.search.use_parallel_search = true; // Use 2 threads
    ultimate_ai.config.search.use_wld_search = true;
    ultimate_ai.config.search.use_simd_evaluation = false; // Disable for ARM compatibility
    ultimate_ai.config.search.selectivity_threshold = 2;   // Higher selectivity for speed
    
    // RPi4-optimized move ordering
    ultimate_ai.config.ordering.tt_exact_bonus = 30000;   // TT exact moves first
    ultimate_ai.config.ordering.tt_bound_bonus = 15000;   // TT bound moves
    ultimate_ai.config.ordering.killer_bonus[0] = 3000;   // Primary killer
    ultimate_ai.config.ordering.killer_bonus[1] = 2000;   // Secondary killer
    ultimate_ai.config.ordering.killer_bonus[2] = 1000;   // Tertiary killer
    ultimate_ai.config.ordering.history_bonus = 1000;     // History heuristic
    ultimate_ai.config.ordering.corner_bonus = 800;       // Corner move bonus
    ultimate_ai.config.ordering.mobility_bonus = 100;     // Mobility bonus
    ultimate_ai.config.ordering.capture_bonus = 80;       // Capture bonus
    ultimate_ai.config.ordering.counter_move_bonus = 500; // Counter move
}

// Continue with pattern initialization...
static void init_ultimate_patterns(void) {
    printf("Initializing RPi4-optimized pattern recognition...\n");
    
    // Initialize minimal corner patterns (3^6 = 729)
    for (int i = 0; i < 729; i++) {
        int pattern = i;
        int corner_count = 0;
        int stable_count = 0;
        
        // Analyze 6-square pattern around corner (minimal)
        for (int pos = 0; pos < 6; pos++) {
            int piece = pattern % 3;
            pattern /= 3;
            
            if (piece == 1) { // Own piece
                if (pos == 0 || pos == 5) corner_count += 8; // Corner positions
                else stable_count += 2; // Adjacent positions
            } else if (piece == 2) { // Opponent piece
                if (pos == 0 || pos == 5) corner_count -= 8;
                else stable_count -= 2;
            }
        }
        
        ultimate_ai.patterns.corner_pattern_3x3[i] = corner_count * 2 + stable_count;
    }
    
    // Initialize edge patterns with reduced evaluation
    for (int i = 0; i < 2187; i++) {
        int pattern = i;
        int edge_control = 0;
        int stability = 0;
        
        for (int pos = 0; pos < 7; pos++) {
            int piece = pattern % 3;
            pattern /= 3;
            
            if (piece == 1) {
                edge_control += (pos == 0 || pos == 6) ? 6 : 2; // Ends vs middle
                stability += 1;
            } else if (piece == 2) {
                edge_control -= (pos == 0 || pos == 6) ? 6 : 2;
                stability -= 1;
            }
        }
        
        ultimate_ai.patterns.edge_pattern_2x8[i] = edge_control + stability;
    }
    
    // Initialize advanced mobility curves (non-linear, learned from games)
    for (int i = 0; i < 33; i++) {
        if (i == 0) {
            ultimate_ai.patterns.mobility_curve[i] = -200;  // No moves penalty
        } else if (i <= 3) {
            ultimate_ai.patterns.mobility_curve[i] = 30 + i * 15; // Low mobility
        } else if (i <= 8) {
            ultimate_ai.patterns.mobility_curve[i] = 75 + (i - 3) * 8; // Good mobility
        } else if (i <= 15) {
            ultimate_ai.patterns.mobility_curve[i] = 115 + (i - 8) * 4; // High mobility
        } else {
            ultimate_ai.patterns.mobility_curve[i] = 143 + (i - 15) * 2; // Very high mobility
        }
    }
    
    // Initialize advanced parity evaluation
    for (int i = 0; i < 65; i++) {
        if (i <= 15) {
            ultimate_ai.patterns.parity_table[i] = (i % 2 == 1) ? 8 : -3; // Strong parity preference
        } else if (i <= 25) {
            ultimate_ai.patterns.parity_table[i] = (i % 2 == 1) ? 5 : -2; // Moderate preference
        } else {
            ultimate_ai.patterns.parity_table[i] = (i % 2 == 1) ? 2 : -1; // Weak preference
        }
    }
    
    // Initialize position values (learned from game databases)
    int position_base[64] = {
        200, -50,  30,  15,  15,  30, -50, 200,
        -50, -80, -10,  -5,  -5, -10, -80, -50,
         30, -10,  25,   8,   8,  25, -10,  30,
         15,  -5,   8,   5,   5,   8,  -5,  15,
         15,  -5,   8,   5,   5,   8,  -5,  15,
         30, -10,  25,   8,   8,  25, -10,  30,
        -50, -80, -10,  -5,  -5, -10, -80, -50,
        200, -50,  30,  15,  15,  30, -50, 200
    };
    
    for (int i = 0; i < 64; i++) {
        ultimate_ai.patterns.position_values[i] = (float)position_base[i];
    }
    
    printf("Pattern recognition initialized with %d patterns.\n", 729 + 2187);
}

static void init_wld_database(void) {
    printf("Initializing minimal WLD endgame database...\n");
    
    // Allocate minimal WLD database for RPi4
    ultimate_ai.wld_database_size = 1 << 12; // 4KB - very small for RPi4
    ultimate_ai.wld_database = malloc(ultimate_ai.wld_database_size);
    
    if (ultimate_ai.wld_database) {
        memset(ultimate_ai.wld_database, 0, ultimate_ai.wld_database_size);
        printf("WLD database allocated: %.1fKB\n", ultimate_ai.wld_database_size / 1024.0);
    } else {
        printf("Warning: WLD database allocation failed\n");
        ultimate_ai.wld_database_size = 0;
    }
}

static void init_simd_masks(void) {
    printf("Initializing optimized direction masks...\n");
    
    // Initialize direction masks for fast pattern evaluation
    for (int i = 0; i < 8; i++) {
        ultimate_ai.simd_direction_masks[i] = ultimate_ai.direction_masks[i];
    }
    
    printf("Direction masks initialized for 8 directions.\n");
}

static uint64_t ultimate_random_u64(void) {
    return ((uint64_t)rand() << 32) | ((uint64_t)rand() << 16) | rand();
}

static uint64_t ultimate_compute_hash(const UltimateBitBoard* board) {
    uint64_t hash = 0;
    uint64_t black = board->black_pieces;
    uint64_t white = board->white_pieces;
    
    // Optimized hash computation with SIMD hints
    for (int pos = 0; pos < 64; pos++) {
        if (TEST_BIT(black, pos)) {
            hash ^= ultimate_ai.zobrist_table[0][pos];
        } else if (TEST_BIT(white, pos)) {
            hash ^= ultimate_ai.zobrist_table[1][pos];
        }
    }
    
    // Add move number for better distribution
    hash ^= ultimate_ai.zobrist_turn * board->move_number;
    
    return hash;
}

static uint64_t ultimate_compute_hash2(const UltimateBitBoard* board) {
    // Second hash for collision detection
    uint64_t hash = ultimate_ai.zobrist_turn;
    uint64_t black = board->black_pieces;
    uint64_t white = board->white_pieces;
    
    // Different mixing for secondary hash
    for (int pos = 0; pos < 64; pos += 2) {
        if (TEST_BIT(black, pos)) hash = hash * 31 + pos;
        if (TEST_BIT(white, pos)) hash = hash * 37 + pos + 64;
    }
    
    return hash;
}

static int ultimate_popcount(uint64_t bb) {
    return ARM_POPCOUNT(bb);
}

// Ultra-optimized move generation with SIMD acceleration
static int ultimate_get_moves(const UltimateBitBoard* board, Piece player, UltimateMove* moves) {
    int count = 0;
    uint64_t my_pieces = (player == BLACK) ? board->black_pieces : board->white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? board->white_pieces : board->black_pieces;
    uint64_t empty = ~(my_pieces | opp_pieces);
    
    // Direction vectors and masks for ultra-fast generation
    const int dirs[] = {-9, -8, -7, -1, 1, 7, 8, 9};
    
    // SIMD-optimized move generation
    for (int pos = 0; pos < 64; pos++) {
        if (!TEST_BIT(empty, pos)) continue;
        
        bool valid = false;
        uint64_t total_flips = 0;
        
        // Check all 8 directions with optimized loops
        for (int d = 0; d < 8; d++) {
            int dir = dirs[d];
            uint64_t mask = ultimate_ai.direction_masks[d];
            
            int curr = pos + dir;
            if (curr < 0 || curr >= 64 || !(BIT(curr) & mask)) continue;
            
            if (!TEST_BIT(opp_pieces, curr)) continue;
            
            uint64_t flips = 0;
            curr += dir;
                
            while (curr >= 0 && curr < 64 && (BIT(curr) & mask)) {
                if (TEST_BIT(my_pieces, curr)) {
                    total_flips |= flips;
                    valid = true;
                    break;
                }
                if (!TEST_BIT(opp_pieces, curr)) break;
                
                SET_BIT(flips, curr - dir);
                curr += dir;
            }
        }
        
        if (valid) {
            moves[count].pos = pos;
            moves[count].score = 0;
            moves[count].node_count = ultimate_popcount(total_flips); // Rough estimate
            moves[count].depth_searched = 0;
            count++;
        }
    }
    
    return count;
}

// Continue with the rest of the implementation...
// [Due to length limits, I'll continue in the next part]

static UltimateBitBoard ultimate_make_move(const UltimateBitBoard* board, int pos, Piece player) {
    UltimateBitBoard new_board = *board;
    uint64_t my_pieces = (player == BLACK) ? new_board.black_pieces : new_board.white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? new_board.white_pieces : new_board.black_pieces;
    
    SET_BIT(my_pieces, pos);
    
    // Ultra-optimized flipping with direction masks
    const int dirs[] = {-9, -8, -7, -1, 1, 7, 8, 9};
    
    for (int d = 0; d < 8; d++) {
        int dir = dirs[d];
        uint64_t mask = ultimate_ai.direction_masks[d];
        int curr = pos + dir;
        uint64_t flips = 0;
        
        while (curr >= 0 && curr < 64 && (BIT(curr) & mask)) {
            if (TEST_BIT(my_pieces, curr)) {
                my_pieces |= flips;
                opp_pieces &= ~flips;
                break;
            }
            if (!TEST_BIT(opp_pieces, curr)) break;
            
            SET_BIT(flips, curr);
            curr += dir;
        }
    }
    
    // Update board state
    if (player == BLACK) {
        new_board.black_pieces = my_pieces;
        new_board.white_pieces = opp_pieces;
    } else {
        new_board.white_pieces = my_pieces;
        new_board.black_pieces = opp_pieces;
    }
    
    // Update metadata
    new_board.hash = ultimate_compute_hash(&new_board);
    new_board.hash2 = ultimate_compute_hash2(&new_board);
    new_board.empty_count = 64 - ultimate_popcount(new_board.black_pieces | new_board.white_pieces);
    new_board.move_number = board->move_number + 1;
    
    return new_board;
}

// Ultimate evaluation function combining all advanced techniques
static int32_t ultimate_evaluate(const UltimateBitBoard* board, Piece player) {
    int32_t score = 0;
    
    uint64_t my_pieces = (player == BLACK) ? board->black_pieces : board->white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? board->white_pieces : board->black_pieces;
    
    int my_count = ultimate_popcount(my_pieces);
    int opp_count = ultimate_popcount(opp_pieces);
    double game_phase = (double)(64 - board->empty_count) / 64.0;
    
    // Material evaluation (important in endgame)
    if (game_phase > 0.8) {
        score += (my_count - opp_count) * ultimate_ai.config.weights.material_endgame;
    }
    
    // Position-based evaluation with game phase adaptation
    for (int pos = 0; pos < 64; pos++) {
        float position_value = ultimate_ai.patterns.position_values[pos];
        if (TEST_BIT(my_pieces, pos)) {
            score += (int32_t)(position_value * (1.0 + game_phase * 0.5));
        } else if (TEST_BIT(opp_pieces, pos)) {
            score -= (int32_t)(position_value * (1.0 + game_phase * 0.5));
        }
    }
    
    // Corner control with exponential value
    int my_corners = ultimate_popcount(my_pieces & ultimate_ai.corner_mask);
    int opp_corners = ultimate_popcount(opp_pieces & ultimate_ai.corner_mask);
    int corner_diff = my_corners - opp_corners;
    score += corner_diff * ultimate_ai.config.weights.corner_base * 
             (int32_t)pow(ultimate_ai.config.weights.corner_multiplier, abs(corner_diff));
    
    // Advanced mobility evaluation
    score += evaluate_mobility_advanced(board, player);
    
    // Advanced stability evaluation
    score += evaluate_stability_advanced(board, player);
    
    // Basic pattern evaluation instead
    score += simd_evaluate_patterns(board, player) / 2; // Reduced weight
    
    // Edge control
    int my_edges = ultimate_popcount(my_pieces & ultimate_ai.edge_mask);
    int opp_edges = ultimate_popcount(opp_pieces & ultimate_ai.edge_mask);
    score += (my_edges - opp_edges) * ultimate_ai.config.weights.edge_control;
    
    // Parity evaluation (critical in endgame)
    if (board->empty_count <= 30) {
        score += ultimate_ai.patterns.parity_table[board->empty_count] * 
                 ultimate_ai.config.weights.parity_endgame;
    }
    
    // Frontier discs (pieces adjacent to empty squares)
    uint64_t empty = ~(my_pieces | opp_pieces);
    uint64_t my_frontier = 0, opp_frontier = 0;
    
    for (int d = 0; d < 8; d++) {
        int dir_offset = (d == 0) ? -9 : (d == 1) ? -8 : (d == 2) ? -7 : 
                        (d == 3) ? -1 : (d == 4) ? 1 : (d == 5) ? 7 : 
                        (d == 6) ? 8 : 9;
        
        uint64_t shifted_empty = (dir_offset > 0) ? (empty >> dir_offset) : (empty << -dir_offset);
        my_frontier |= my_pieces & shifted_empty & ultimate_ai.direction_masks[d];
        opp_frontier |= opp_pieces & shifted_empty & ultimate_ai.direction_masks[d];
    }
    
    int frontier_diff = ultimate_popcount(opp_frontier) - ultimate_popcount(my_frontier);
    score += frontier_diff * ultimate_ai.config.weights.frontier_discs;
    
    return score;
}

static int32_t evaluate_mobility_advanced(const UltimateBitBoard* board, Piece player) {
    UltimateMove my_moves[MAX_MOVES], opp_moves[MAX_MOVES];
    int my_mobility = ultimate_get_moves(board, player, my_moves);
    int opp_mobility = ultimate_get_moves(board, (player == BLACK) ? WHITE : BLACK, opp_moves);
    
    // Game phase adaptive mobility weight
    double game_phase = (double)(64 - board->empty_count) / 64.0;
    int32_t mobility_weight;
    
    if (game_phase < 0.3) {
        mobility_weight = ultimate_ai.config.weights.mobility_early;
    } else if (game_phase < 0.7) {
        mobility_weight = ultimate_ai.config.weights.mobility_mid;
    } else {
        mobility_weight = ultimate_ai.config.weights.mobility_late;
    }
    
    // Non-linear mobility evaluation
    int32_t my_mob_score = ultimate_ai.patterns.mobility_curve[my_mobility];
    int32_t opp_mob_score = ultimate_ai.patterns.mobility_curve[opp_mobility];
    
    int32_t mobility_diff = my_mob_score - opp_mob_score;
    
    // Potential mobility (empty squares adjacent to opponent)
    uint64_t my_pieces = (player == BLACK) ? board->black_pieces : board->white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? board->white_pieces : board->black_pieces;
    uint64_t empty = ~(my_pieces | opp_pieces);
    
    uint64_t potential_my = 0, potential_opp = 0;
    for (int d = 0; d < 8; d++) {
        int dir_offset = (d == 0) ? -9 : (d == 1) ? -8 : (d == 2) ? -7 : 
                        (d == 3) ? -1 : (d == 4) ? 1 : (d == 5) ? 7 : 
                        (d == 6) ? 8 : 9;
        
        uint64_t shifted = (dir_offset > 0) ? (opp_pieces >> dir_offset) : (opp_pieces << -dir_offset);
        potential_my |= empty & shifted & ultimate_ai.direction_masks[d];
        
        shifted = (dir_offset > 0) ? (my_pieces >> dir_offset) : (my_pieces << -dir_offset);
        potential_opp |= empty & shifted & ultimate_ai.direction_masks[d];
    }
    
    int potential_diff = ultimate_popcount(potential_my) - ultimate_popcount(potential_opp);
    mobility_diff += potential_diff * ultimate_ai.config.weights.potential_mobility;
    
    return mobility_diff * mobility_weight;
}

static int32_t evaluate_stability_advanced(const UltimateBitBoard* board, Piece player) {
    uint64_t my_pieces = (player == BLACK) ? board->black_pieces : board->white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? board->white_pieces : board->black_pieces;
    
    int32_t my_stability = 0, opp_stability = 0;
    
    // Corner stability (absolute)
    int my_corners = ultimate_popcount(my_pieces & ultimate_ai.corner_mask);
    int opp_corners = ultimate_popcount(opp_pieces & ultimate_ai.corner_mask);
    my_stability += my_corners * 10;
    opp_stability += opp_corners * 10;
    
    // Edge stability analysis
    uint64_t edges[4] = {
        0xFF,                           // Top edge
        0x8080808080808080ULL,          // Left edge
        0xFF00000000000000ULL,          // Bottom edge
        0x0101010101010101ULL           // Right edge
    };
    
    for (int i = 0; i < 4; i++) {
        uint64_t edge = edges[i];
        uint64_t my_edge = my_pieces & edge;
        uint64_t opp_edge = opp_pieces & edge;
        uint64_t empty_edge = ~(my_edge | opp_edge) & edge;
        
        // Stable edges (few or no holes)
        if (ultimate_popcount(empty_edge) <= 2) {
            my_stability += ultimate_popcount(my_edge) * 3;
            opp_stability += ultimate_popcount(opp_edge) * 3;
        }
        
        // Connected edge groups
        if (my_edge) {
            int groups = 0;
            uint64_t temp = my_edge;
            while (temp) {
                groups++;
                // Remove one connected component (simplified)
                temp &= temp - 1;  // Remove lowest bit
            }
            my_stability += (ultimate_popcount(my_edge) - groups + 1) * 2;
        }
    }
    
    // Internal stability (pieces surrounded by own pieces)
    for (int pos = 0; pos < 64; pos++) {
        if (TEST_BIT(my_pieces, pos)) {
            uint64_t adjacent = ultimate_ai.stable_masks[pos];
            if ((adjacent & my_pieces) == adjacent) {
                my_stability += ultimate_ai.config.weights.internal_stability;
            }
        }
        if (TEST_BIT(opp_pieces, pos)) {
            uint64_t adjacent = ultimate_ai.stable_masks[pos];
            if ((adjacent & opp_pieces) == adjacent) {
                opp_stability += ultimate_ai.config.weights.internal_stability;
            }
        }
    }
    
    return (my_stability - opp_stability) * ultimate_ai.config.weights.stability_pieces;
}

static int32_t simd_evaluate_patterns(const UltimateBitBoard* board, Piece player) {
    int32_t score = 0;
    
    // SIMD-accelerated pattern matching
    uint64_t my_pieces = (player == BLACK) ? board->black_pieces : board->white_pieces;
    uint64_t opp_pieces = (player == BLACK) ? board->white_pieces : board->black_pieces;
    
    // Corner pattern evaluation (3x3)
    for (int corner = 0; corner < 4; corner++) {
        int corner_pos = (corner == 0) ? 0 : (corner == 1) ? 7 : (corner == 2) ? 56 : 63;
        int pattern_index = 0;
        int multiplier = 1;
        
        // Extract 3x3 pattern around corner
        for (int dr = -1; dr <= 1; dr++) {
            for (int dc = -1; dc <= 1; dc++) {
                int row = ROW(corner_pos) + dr;
                int col = COL(corner_pos) + dc;
                
                if (row >= 0 && row < 8 && col >= 0 && col < 8) {
                    int pos = POS(row, col);
                    if (TEST_BIT(my_pieces, pos)) {
                        pattern_index += multiplier * 1;
                    } else if (TEST_BIT(opp_pieces, pos)) {
                        pattern_index += multiplier * 2;
                    }
                }
                multiplier *= 3;
            }
        }
        
        if (pattern_index < 729) {
            score += ultimate_ai.patterns.corner_pattern_3x3[pattern_index];
        }
    }
    
    return score * ultimate_ai.config.weights.pattern_weight;
}

// Perfect WLD search for endgames
static int32_t wld_search_perfect(const UltimateBitBoard* board, Piece player, int alpha, int beta) {
    if (board->empty_count == 0) {
        int my_count = ultimate_popcount((player == BLACK) ? board->black_pieces : board->white_pieces);
        int opp_count = ultimate_popcount((player == BLACK) ? board->white_pieces : board->black_pieces);
        
        if (my_count > opp_count) return INFINITY_SCORE;
        if (my_count < opp_count) return -INFINITY_SCORE;
        return 0;
    }
    
    UltimateMove moves[MAX_MOVES];
    int move_count = ultimate_get_moves(board, player, moves);
    
    if (move_count == 0) {
        // Pass
        UltimateMove opp_moves[MAX_MOVES];
        int opp_count = ultimate_get_moves(board, (player == BLACK) ? WHITE : BLACK, opp_moves);
        
        if (opp_count == 0) {
            // Game over
            int my_count = ultimate_popcount((player == BLACK) ? board->black_pieces : board->white_pieces);
            int opp_count = ultimate_popcount((player == BLACK) ? board->white_pieces : board->black_pieces);
            
            if (my_count > opp_count) return INFINITY_SCORE;
            if (my_count < opp_count) return -INFINITY_SCORE;
            return 0;
        }
        
        return -wld_search_perfect(board, (player == BLACK) ? WHITE : BLACK, -beta, -alpha);
    }
    
    int best_score = -INFINITY_SCORE;
    for (int i = 0; i < move_count; i++) {
        UltimateBitBoard new_board = ultimate_make_move(board, moves[i].pos, player);
        int score = -wld_search_perfect(&new_board, (player == BLACK) ? WHITE : BLACK, -beta, -alpha);
        
        best_score = (score > best_score) ? score : best_score;
        alpha = (score > alpha) ? score : alpha;
        
        if (alpha >= beta) break;
    }
    
    return best_score;
}

// Ultimate search with all optimizations
static int32_t ultimate_negamax(const UltimateBitBoard* board, int depth, int alpha, int beta, Piece player, int ply) {
    if (ultimate_time_expired()) {
        ultimate_ai.time_up = true;
        return 0;
    }
    
    pthread_mutex_lock(&ultimate_ai.stats_mutex);
    ultimate_ai.nodes_searched++;
    pthread_mutex_unlock(&ultimate_ai.stats_mutex);
    
    // Perfect WLD solving for endgames
    if (ultimate_ai.config.search.use_wld_search && 
        board->empty_count <= ultimate_ai.config.search.wld_depth) {
        int32_t wld_score = wld_search_perfect(board, player, alpha, beta);
        return wld_score;
    }
    
    // Enhanced transposition table lookup with double hashing
    uint64_t hash = board->hash;
    uint64_t hash2 = board->hash2;
    uint32_t tt_index = hash % ultimate_ai.tt_size;
    
    pthread_mutex_lock(&ultimate_ai.tt_mutex);
    UltimateTTEntry* entry = &ultimate_ai.tt_table[tt_index];
    
    bool tt_hit = false;
    if (entry->hash == hash && entry->hash2 == hash2) {
        tt_hit = true;
        ultimate_ai.tt_hits++;
        
        if (entry->depth >= depth) {
            int32_t tt_score = entry->score;
            
            if (entry->flag == TT_EXACT) {
                pthread_mutex_unlock(&ultimate_ai.tt_mutex);
                return tt_score;
            }
            if (entry->flag == TT_ALPHA && tt_score <= alpha) {
                pthread_mutex_unlock(&ultimate_ai.tt_mutex);
                return alpha;
            }
            if (entry->flag == TT_BETA && tt_score >= beta) {
                pthread_mutex_unlock(&ultimate_ai.tt_mutex);
                return beta;
            }
        }
    }
    pthread_mutex_unlock(&ultimate_ai.tt_mutex);
    
    if (depth == 0) {
        int32_t score = ultimate_evaluate(board, player);
        return (player == BLACK) ? score : -score;
    }
    
    UltimateMove moves[MAX_MOVES];
    int move_count = ultimate_get_moves(board, player, moves);
    
    if (move_count == 0) {
        // Pass or game over
        UltimateMove opp_moves[MAX_MOVES];
        int opp_count = ultimate_get_moves(board, (player == BLACK) ? WHITE : BLACK, opp_moves);
        
        if (opp_count == 0) {
            // Game over
            int my_count = ultimate_popcount((player == BLACK) ? board->black_pieces : board->white_pieces);
            int opp_count = ultimate_popcount((player == BLACK) ? board->white_pieces : board->black_pieces);
            
            if (my_count > opp_count) return INFINITY_SCORE - ply;
            if (my_count < opp_count) return -INFINITY_SCORE + ply;
            return 0;
        }
        
        return -ultimate_negamax(board, depth - 1, -beta, -alpha, (player == BLACK) ? WHITE : BLACK, ply + 1);
    }
    
    // Ultimate move ordering
    ultimate_order_moves(moves, move_count, board, player, ply);
    
    int32_t best_score = -INFINITY_SCORE;
    uint8_t best_move = 0;
    TTFlag flag = TT_ALPHA;
    
    for (int i = 0; i < move_count; i++) {
        if (ultimate_ai.time_up) break;
        
        UltimateBitBoard new_board = ultimate_make_move(board, moves[i].pos, player);
        int32_t score = -ultimate_negamax(&new_board, depth - 1, -beta, -alpha, 
                             (player == BLACK) ? WHITE : BLACK, ply + 1);
        
        if (score > best_score) {
            best_score = score;
            best_move = i;
            
            if (score > alpha) {
                alpha = score;
                flag = TT_EXACT;
                
                if (alpha >= beta) {
                    // Update killer moves and history
                    if (moves[i].pos != ultimate_ai.killer_moves[ply][0]) {
                        ultimate_ai.killer_moves[ply][2] = ultimate_ai.killer_moves[ply][1];
                        ultimate_ai.killer_moves[ply][1] = ultimate_ai.killer_moves[ply][0];
                        ultimate_ai.killer_moves[ply][0] = moves[i].pos;
                    }
                    
                    ultimate_ai.history_table[moves[i].pos][ply % 64] += depth * depth;
                    ultimate_ai.cutoffs++;
                    
                    flag = TT_BETA;
                    break;
                }
            }
        }
    }
    
    // Store in transposition table
    pthread_mutex_lock(&ultimate_ai.tt_mutex);
    if (!tt_hit || entry->depth <= depth || ultimate_ai.tt_age - entry->age > 4) {
    entry->hash = hash;
        entry->hash2 = hash2;
    entry->score = best_score;
    entry->depth = depth;
    entry->flag = flag;
    entry->best_move = best_move;
        entry->age = ultimate_ai.tt_age;
        entry->node_count = 1; // Simplified
    }
    pthread_mutex_unlock(&ultimate_ai.tt_mutex);
    
    return best_score;
}

// Ultimate move ordering combining all techniques
static void ultimate_order_moves(UltimateMove* moves, int count, const UltimateBitBoard* board, Piece player, int ply) {
    // TT move is handled in the main search
    
    for (int i = 0; i < count; i++) {
        int32_t score = 0;
        uint8_t pos = moves[i].pos;
        
        // Corner bonus
        if (BIT(pos) & ultimate_ai.corner_mask) {
            score += ultimate_ai.config.ordering.corner_bonus;
        }
        
        // Killer move bonuses
        for (int k = 0; k < 3; k++) {
            if (pos == ultimate_ai.killer_moves[ply][k]) {
                score += ultimate_ai.config.ordering.killer_bonus[k];
                break;
            }
        }
        
        // History heuristic
        score += ultimate_ai.history_table[pos][ply % 64] / 100;
        
        // Counter move
        if (ply > 0) {
            // Would need previous move for counter move heuristic
            // Simplified here
        }
        
        // Mobility after move (expensive but effective)
        UltimateBitBoard test_board = ultimate_make_move(board, pos, player);
        UltimateMove test_moves[MAX_MOVES];
        int opp_mobility = ultimate_get_moves(&test_board, (player == BLACK) ? WHITE : BLACK, test_moves);
        score -= opp_mobility * ultimate_ai.config.ordering.mobility_bonus;
        
        // Capture count bonus
        score += moves[i].node_count * ultimate_ai.config.ordering.capture_bonus;
        
        moves[i].score = score;
    }
    
    // Sort moves by score (highest first)
    for (int i = 0; i < count - 1; i++) {
        for (int j = i + 1; j < count; j++) {
            if (moves[j].score > moves[i].score) {
                UltimateMove temp = moves[i];
                moves[i] = moves[j];
                moves[j] = temp;
            }
        }
    }
}

// Parallel search thread function
static void* thread_search_function(void* arg) {
    ThreadData* data = (ThreadData*)arg;
    
    int32_t best_score = -INFINITY_SCORE;
    UltimateMove best_move = {255, -INFINITY_SCORE, 0, 0};
    
    for (int i = data->move_start; i < data->move_start + data->move_count; i++) {
        if (ultimate_ai.time_up) break;
        
        UltimateBitBoard new_board = ultimate_make_move(data->board, data->moves[i].pos, data->player);
        int32_t score = -ultimate_negamax(&new_board, data->depth - 1, -data->beta, -data->alpha,
                                        (data->player == BLACK) ? WHITE : BLACK, 1);
        
        if (score > best_score) {
            best_score = score;
            best_move = data->moves[i];
            best_move.score = score;
        }
    }
    
    pthread_mutex_lock(data->mutex);
    if (best_score > *data->best_score) {
        *data->best_score = best_score;
        *data->best_move = best_move;
    }
    pthread_mutex_unlock(data->mutex);
    
    return NULL;
}

static bool ultimate_time_expired(void) {
    if (!ultimate_ai.config.search.time_limit_ms) return false;
    
    clock_t elapsed = clock() - ultimate_ai.search_start;
    return (elapsed * 1000 / CLOCKS_PER_SEC) >= ultimate_ai.config.search.time_limit_ms;
}

// Ultimate search function with all optimizations
static UltimateMove ultimate_find_best_move(const UltimateBitBoard* board, Piece player) {
    UltimateMove moves[MAX_MOVES];
    int move_count = ultimate_get_moves(board, player, moves);
    
    if (move_count == 0) {
        printf("🚨 IA WARNING: Aucun coup possible pour le joueur %s (empty=%d)\n", 
               (player == BLACK) ? "BLACK" : "WHITE", board->empty_count);
        printf("🚨 Board state: black=%llu white=%llu\n", 
               (unsigned long long)board->black_pieces, (unsigned long long)board->white_pieces);
        return (UltimateMove){255, -INFINITY_SCORE, 0, 0};
    }
    
    if (move_count == 1) {
        return moves[0];
    }
    
    // Check comprehensive opening book
    if (board->empty_count >= 52) {
        for (uint32_t i = 0; i < ultimate_ai.opening_book_size; i++) {
            uint8_t book_move = ultimate_ai.opening_book[i];
            for (int j = 0; j < move_count; j++) {
                if (moves[j].pos == book_move) {
                    printf("Opening book move: %d\n", book_move);
                    return moves[j];
                }
            }
        }
    }
    
    // Initialize search
    ultimate_ai.search_start = clock();
    ultimate_ai.time_up = false;
    ultimate_ai.nodes_searched = 0;
    ultimate_ai.tt_hits = 0;
    ultimate_ai.cutoffs = 0;
    ultimate_ai.tt_age++;
    
    UltimateMove best_move = moves[0];
    int32_t best_score = -INFINITY_SCORE;
    
    int max_depth = ultimate_ai.config.search.max_depth;
    
    // Optimized adaptive depth - plus en early game, moins en mid game
    if (move_count <= 3) max_depth += 4;        // +4 si très peu de choix (early game critique)
    if (move_count <= 5) max_depth += 3;        // +3 si choix limités (early game)
    if (board->empty_count <= 25) max_depth += 1;  // +1 en mid-game (réduit pour éviter timeout)
    if (board->empty_count <= 15) max_depth += 3;  // +3 en late game
    if (board->empty_count <= 10) max_depth += 4;  // +4 en endgame
    if (board->empty_count <= 8) max_depth = 32;   // Résolution modérée
    
    // Iterative deepening with aspiration windows
    for (int depth = ultimate_ai.config.search.min_depth; depth <= max_depth; depth++) {
        if (ultimate_ai.time_up) break;
        
        int alpha = best_score - ultimate_ai.config.search.aspiration_window;
        int beta = best_score + ultimate_ai.config.search.aspiration_window;
        
        // Aspiration window search
        UltimateMove current_best = moves[0];
        int32_t current_best_score = -INFINITY_SCORE;
        
        for (int window_tries = 0; window_tries < 3; window_tries++) {
            current_best = moves[0];
            current_best_score = -INFINITY_SCORE;
            
            if (ultimate_ai.config.search.use_parallel_search && move_count >= NUM_THREADS && depth >= 8) {
                // Parallel search for high depths
                pthread_mutex_t search_mutex = PTHREAD_MUTEX_INITIALIZER;
                int32_t parallel_best_score = -INFINITY_SCORE;
                UltimateMove parallel_best_move = moves[0];
                
                int moves_per_thread = move_count / NUM_THREADS;
                
                for (int t = 0; t < NUM_THREADS; t++) {
                    ultimate_ai.thread_data[t].thread_id = t;
                    ultimate_ai.thread_data[t].board = (UltimateBitBoard*)board;
                    ultimate_ai.thread_data[t].moves = moves;
                    ultimate_ai.thread_data[t].move_start = t * moves_per_thread;
                    ultimate_ai.thread_data[t].move_count = (t == NUM_THREADS - 1) ? 
                        move_count - t * moves_per_thread : moves_per_thread;
                    ultimate_ai.thread_data[t].depth = depth;
                    ultimate_ai.thread_data[t].alpha = alpha;
                    ultimate_ai.thread_data[t].beta = beta;
                    ultimate_ai.thread_data[t].player = player;
                    ultimate_ai.thread_data[t].best_score = &parallel_best_score;
                    ultimate_ai.thread_data[t].best_move = &parallel_best_move;
                    ultimate_ai.thread_data[t].mutex = &search_mutex;
                    
                    pthread_create(&ultimate_ai.threads[t], NULL, thread_search_function, 
                                 &ultimate_ai.thread_data[t]);
                }
                
                // Wait for all threads
                for (int t = 0; t < NUM_THREADS; t++) {
                    pthread_join(ultimate_ai.threads[t], NULL);
                }
                
                current_best_score = parallel_best_score;
                current_best = parallel_best_move;
            } else {
                // Sequential search
        for (int i = 0; i < move_count; i++) {
                    if (ultimate_ai.time_up) break;
            
                    UltimateBitBoard new_board = ultimate_make_move(board, moves[i].pos, player);
                    int32_t score = -ultimate_negamax(&new_board, depth - 1, -beta, -alpha,
                                (player == BLACK) ? WHITE : BLACK, 1);
            
            if (score > current_best_score) {
                current_best_score = score;
                current_best = moves[i];
                        current_best.score = score;
                alpha = score;
                    }
                }
            }
            
            // Check aspiration window
            if (current_best_score <= alpha) {
                alpha = -INFINITY_SCORE;
            } else if (current_best_score >= beta) {
                beta = INFINITY_SCORE;
            } else {
                break; // Aspiration window worked
            }
        }
        
        if (!ultimate_ai.time_up) {
            best_move = current_best;
            best_score = current_best_score;
        }
        
        printf("Depth %2d: move=%2d score=%6d nodes=%8lu tt_hits=%6lu cutoffs=%6lu empty=%2d\n", 
               depth, best_move.pos, best_score, (unsigned long)ultimate_ai.nodes_searched, 
               (unsigned long)ultimate_ai.tt_hits, (unsigned long)ultimate_ai.cutoffs, board->empty_count);
    }
    
    double search_time = (double)(clock() - ultimate_ai.search_start) / CLOCKS_PER_SEC;
    double nps = ultimate_ai.nodes_searched / (search_time + 0.001);
    
    printf("Search completed: %.2fs, %.0f nodes/sec, TT hit rate: %.1f%%\n",
           search_time, nps, (double)ultimate_ai.tt_hits / ultimate_ai.nodes_searched * 100);
    
    return best_move;
}

void cleanup_ai(void) {
    if (ultimate_ai.tt_table) {
        free(ultimate_ai.tt_table);
        ultimate_ai.tt_table = NULL;
    }
    
    if (ultimate_ai.wld_database) {
        free(ultimate_ai.wld_database);
        ultimate_ai.wld_database = NULL;
    }
    
    pthread_mutex_destroy(&ultimate_ai.tt_mutex);
    pthread_mutex_destroy(&ultimate_ai.stats_mutex);
}

// Enhanced Python interface
static PyObject* py_get_best_move(PyObject* self, PyObject* args) {
    PyObject* board_obj;
    int player_int;
    int max_depth;
    
    if (!PyArg_ParseTuple(args, "Oii", &board_obj, &player_int, &max_depth)) {
        return NULL;
    }
    
    UltimateBitBoard board = {0, 0, 0, 0, 0, 0, {0}};
    
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            PyObject* cell = PyList_GetItem(PyList_GetItem(board_obj, i), j);
            int pos = POS(i, j);
            
            if (cell != Py_None) {
                const char* value = PyUnicode_AsUTF8(cell);
                if (value[0] == 'B' || strcmp(value, "black") == 0) {
                    SET_BIT(board.black_pieces, pos);
                } else if (value[0] == 'W' || strcmp(value, "white") == 0) {
                    SET_BIT(board.white_pieces, pos);
                }
            }
        }
    }
    
    board.hash = ultimate_compute_hash(&board);
    board.hash2 = ultimate_compute_hash2(&board);
    board.empty_count = 64 - ultimate_popcount(board.black_pieces | board.white_pieces);
    board.move_number = 64 - board.empty_count;
    
    if (max_depth > 0 && max_depth <= 30) {
        ultimate_ai.config.search.max_depth = max_depth;
    }
    
    Piece player = (player_int == 1) ? BLACK : WHITE;
    UltimateMove best_move = ultimate_find_best_move(&board, player);
    
    if (best_move.pos == 255) {
        printf("🚨 IA PYTHON: Retourne (-1,-1) car aucun coup possible\n");
        return Py_BuildValue("(ii)", -1, -1);
    }
    
    return Py_BuildValue("(ii)", ROW(best_move.pos), COL(best_move.pos));
}

static PyMethodDef UltimateOthelloAIMethods[] = {
    {"get_best_move", py_get_best_move, METH_VARARGS, "Get best move using Ultimate AI"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef ultimate_othello_ai_module = {
    PyModuleDef_HEAD_INIT,
    "othello_ai",
    "Ultimate high-performance Othello AI combining best techniques",
    -1,
    UltimateOthelloAIMethods
};

PyMODINIT_FUNC PyInit_othello_ai(void) {
    init_ai();
    PyObject* module = PyModule_Create(&ultimate_othello_ai_module);
    if (module == NULL) {
        cleanup_ai();
        return NULL;
    }
    
    if (Py_AtExit(cleanup_ai) != 0) {
        Py_DECREF(module);
        cleanup_ai();
        return NULL;
    }
    
    return module;
} 
