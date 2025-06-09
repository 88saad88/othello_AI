#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <float.h>

// 🔥 VERSION ZERO THREADING COMPLÈTEMENT
// Plus de pthread du tout !

#define BOARD_SIZE 8
#define MAX_DEPTH 32                // 🔥 Réduit de 64 pour optimiser
#define MAX_MOVES 64
#define HASH_SIZE 250000           // 🔥 Réduit de 2M à 250k pour économiser RAM
#define MAX_PATTERNS 100           // 🔥 Réduit de 500 à 100
#define MAX_PATTERN_SIZE 8         // 🔥 Réduit de 12 à 8 
#define MAX_ENDGAME_DB 50000       // 🔥 Réduit de 500k à 50k
#define MAX_THREADS 1              // 🔥 Pas de threading sur RPi
#define ASPIRATION_WINDOW 75       // 🔥 Augmenté pour profondeurs élevées
#define QUIESCENCE_DEPTH 4         // 🔥 Augmenté pour meilleure précision
#define KILLER_MOVES 3             // 🔥 Augmenté pour profondeurs élevées
#define NULL_MOVE_R_OPENING 2      // 🔥 Réduit pour version agressive
#define NULL_MOVE_R_MIDGAME 2      
#define NULL_MOVE_R_ENDGAME 1
#define LMR_MIN_DEPTH 4            // 🔥 Augmenté pour plus de sélectivité
#define FUTILITY_MARGIN_OPENING 200 // 🔥 Augmenté pour profondeurs élevées
#define FUTILITY_MARGIN_MIDGAME 250
#define FUTILITY_MARGIN_ENDGAME 150
#define RAZOR_MARGIN_OPENING 400   // 🔥 Augmenté pour version agressive
#define RAZOR_MARGIN_MIDGAME 500
#define RAZOR_MARGIN_ENDGAME 300

// Game phases
typedef enum {
    OPENING,
    MIDGAME,
    ENDGAME
} GamePhase;

// Enhanced board representation with symmetry
typedef struct {
    char board[BOARD_SIZE][BOARD_SIZE];
    unsigned long long hash;
    int symmetry;  // 0-7 for different symmetries
    GamePhase phase;  // 0: opening, 1: midgame, 2: endgame
} Board;

// Enhanced move structure
typedef struct {
    int row;
    int col;
    int score;
    int history_score;
    int killer_score;
} Move;

// Enhanced pattern structure with more features
typedef struct {
    int positions[MAX_PATTERN_SIZE][2];
    int size;
    int score;
    int frequency;
    float success_rate;
    int phase;  // OPENING, MIDGAME, or ENDGAME
    int complexity;  // Position complexity when pattern was successful
    float win_rate;  // Win rate when pattern is played
    int last_used;  // Last time pattern was used
} Pattern;

// Enhanced transposition table entry
typedef struct {
    unsigned long long hash;
    int depth;
    int score;
    char flag;
    time_t timestamp;
    int age;
} TTEntry;

// Enhanced search state
typedef struct {
    int depth;
    int score;
    Move best_move;
    time_t start_time;
    int time_limit;
    int nodes_searched;
    int quiescence_nodes;
    int phase;  // 0: opening, 1: midgame, 2: endgame
    float time_used;
} SearchState;

// 🔥 Variables globales ZERO THREADING
static struct {
    TTEntry* transposition_table;
    int killer_moves[MAX_DEPTH][KILLER_MOVES][2];
    int history_table[BOARD_SIZE][BOARD_SIZE];
    unsigned long long zobrist_table[BOARD_SIZE][BOARD_SIZE][2];
    int nodes_searched;
    int defensive_mode;
    float defensive_threshold;
} globals;

// Dynamic pattern database - ZERO THREADING
static struct {
    Pattern* patterns;
    int size;
    int capacity;
} pattern_db;

// Enhanced endgame database
typedef struct {
    unsigned long long hash;
    Move best_move;
    int score;
    int depth;
    time_t timestamp;
} EndgameEntry;

static struct {
    EndgameEntry* entries;
    int size;
    int capacity;
} endgame_db;

// Weight arrays for different game phases
static const int opening_weights[BOARD_SIZE][BOARD_SIZE] = {
    {120, -20, 20, 5, 5, 20, -20, 120},
    {-20, -40, -5, -5, -5, -5, -40, -20},
    {20, -5, 15, 3, 3, 15, -5, 20},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {20, -5, 15, 3, 3, 15, -5, 20},
    {-20, -40, -5, -5, -5, -5, -40, -20},
    {120, -20, 20, 5, 5, 20, -20, 120}
};

static const int midgame_weights[BOARD_SIZE][BOARD_SIZE] = {
    {100, -10, 10, 5, 5, 10, -10, 100},
    {-10, -20, -5, -5, -5, -5, -20, -10},
    {10, -5, 10, 3, 3, 10, -5, 10},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {10, -5, 10, 3, 3, 10, -5, 10},
    {-10, -20, -5, -5, -5, -5, -20, -10},
    {100, -10, 10, 5, 5, 10, -10, 100}
};

static const int endgame_weights[BOARD_SIZE][BOARD_SIZE] = {
    {80, -5, 5, 3, 3, 5, -5, 80},
    {-5, -10, -3, -3, -3, -3, -10, -5},
    {5, -3, 5, 2, 2, 5, -3, 5},
    {3, -3, 2, 2, 2, 2, -3, 3},
    {3, -3, 2, 2, 2, 2, -3, 3},
    {5, -3, 5, 2, 2, 5, -3, 5},
    {-5, -10, -3, -3, -3, -3, -10, -5},
    {80, -5, 5, 3, 3, 5, -5, 80}
};

// Time manager structure
static struct {
    float base_time;
    float phase_multipliers[3];  // For each game phase
    float complexity_multiplier;
    float critical_position_multiplier;
    int min_time;
    int max_time;
    float learning_rate;
} time_manager = {
    .base_time = 5.0f,
    .phase_multipliers = {1.0f, 1.2f, 1.5f},  // Opening, Midgame, Endgame
    .complexity_multiplier = 0.1f,
    .critical_position_multiplier = 1.5f,
    .min_time = 1,
    .max_time = 30,
    .learning_rate = 0.1f
};

// Move cache structure
static struct {
    unsigned long long hash;
    Move best_move;
    time_t timestamp;
} move_cache[1000];

// 🔥 PLUS DE THREADDATA - RASPBERRY PI ZERO THREADING

// Function declarations
void init_globals(void);
void cleanup_globals(void);
void update_pattern_success(Pattern* pattern, int success);
void compress_endgame_db(void);
int get_phase(Board* board);
float calculate_time_limit(Board* board);
void order_moves(Move* moves, int count, Board* board, int depth);
int quiescence_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state);
int aspiration_window_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state);
void update_history_score(int row, int col, int depth);
void update_killer_move(int row, int col, int depth);
int evaluate_position(Board* board, char player, int phase);
int evaluate_mobility(Board* board, char player, int phase);
int evaluate_potential_mobility(Board* board, char player);
int evaluate_patterns(Board* board, char player);
void learn_from_position(Board* board, int score, int success);
int negamax(Board* board, int depth, int alpha, int beta, char player, unsigned long long hash, SearchState* state);
int is_endgame(Board* board);
int get_valid_moves(char board[BOARD_SIZE][BOARD_SIZE], char player, Move* moves);
int is_valid_position(int row, int col);
void make_move(char board[BOARD_SIZE][BOARD_SIZE], int row, int col, char player);
void init_zobrist(void);
int get_search_depth(Board* board, int max_depth);
Move get_best_move(Board* board, char player, int max_depth);

// Default position weights
static const int position_weights[BOARD_SIZE][BOARD_SIZE] = {
    {120, -20, 20, 5, 5, 20, -20, 120},
    {-20, -40, -5, -5, -5, -5, -40, -20},
    {20, -5, 15, 3, 3, 15, -5, 20},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {20, -5, 15, 3, 3, 15, -5, 20},
    {-20, -40, -5, -5, -5, -5, -40, -20},
    {120, -20, 20, 5, 5, 20, -20, 120}
};

// Helper function to check if position is valid
int is_valid_position(int row, int col) {
    return row >= 0 && row < BOARD_SIZE && col >= 0 && col < BOARD_SIZE;
}

// Helper function to get valid moves
int get_valid_moves(char board[BOARD_SIZE][BOARD_SIZE], char player, Move* moves) {
    int count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board[i][j] == 0) {  // Empty square
                // Check all 8 directions
                int valid = 0;
                for (int di = -1; di <= 1; di++) {
                    for (int dj = -1; dj <= 1; dj++) {
                        if (di == 0 && dj == 0) continue;
                        
                        int r = i + di;
                        int c = j + dj;
                        int found_opponent = 0;
                        
                        while (is_valid_position(r, c)) {
                            if (board[r][c] == 0) break;
                            if (board[r][c] == player) {
                                if (found_opponent) {
                                    valid = 1;
                                    break;
                                }
                                break;
                            }
                            found_opponent = 1;
                            r += di;
                            c += dj;
                        }
                        if (valid) break;
                    }
                    if (valid) break;
                }
                
                if (valid) {
                    moves[count].row = i;
                    moves[count].col = j;
                    count++;
                }
            }
        }
    }
    return count;
}

// Helper function to make a move
void make_move(char board[BOARD_SIZE][BOARD_SIZE], int row, int col, char player) {
    board[row][col] = player;
    
    // Flip pieces in all 8 directions
    for (int di = -1; di <= 1; di++) {
        for (int dj = -1; dj <= 1; dj++) {
            if (di == 0 && dj == 0) continue;
            
            int r = row + di;
            int c = col + dj;
            int found_opponent = 0;
            int flip_count = 0;
            
            while (is_valid_position(r, c)) {
                if (board[r][c] == 0) break;
                if (board[r][c] == player) {
                    if (found_opponent) {
                        // Flip all pieces in between
                        for (int i = 0; i < flip_count; i++) {
                            r -= di;
                            c -= dj;
                            board[r][c] = player;
                        }
                    }
                    break;
                }
                found_opponent = 1;
                flip_count++;
                r += di;
                c += dj;
            }
        }
    }
}

// Initialize Zobrist hashing
void init_zobrist(void) {
    srand((unsigned int)time(NULL));
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            for (int k = 0; k < 2; k++) {
                globals.zobrist_table[i][j][k] = ((unsigned long long)rand() << 32) | rand();
            }
        }
    }
}

// Add error handling for thread operations
#define THREAD_CHECK(expr) do { \
    int ret = (expr); \
    if (ret != 0) { \
        fprintf(stderr, "Thread error at %s:%d: %s\n", __FILE__, __LINE__, strerror(ret)); \
        return NULL; \
    } \
} while(0)

// Add memory allocation check macro
#define MEM_CHECK(ptr) do { \
    if ((ptr) == NULL) { \
        fprintf(stderr, "Memory allocation failed at %s:%d\n", __FILE__, __LINE__); \
        return NULL; \
    } \
} while(0)

// Define should_prune function
int should_prune(Board* board, int depth, int alpha, int beta, int best_score, int phase) {
    // Don't prune at root or in endgame
    if (depth <= 1 || phase == ENDGAME) {
        return 0;
    }

    // Futility pruning
    int futility_margin;
    switch (phase) {
        case OPENING:
            futility_margin = FUTILITY_MARGIN_OPENING;
            break;
        case MIDGAME:
            futility_margin = FUTILITY_MARGIN_MIDGAME;
            break;
        default:
            futility_margin = FUTILITY_MARGIN_ENDGAME;
    }

    if (best_score + futility_margin <= alpha) {
        return 1;
    }

    // Razor pruning
    int razor_margin;
    switch (phase) {
        case OPENING:
            razor_margin = RAZOR_MARGIN_OPENING;
            break;
        case MIDGAME:
            razor_margin = RAZOR_MARGIN_MIDGAME;
            break;
        default:
            razor_margin = RAZOR_MARGIN_ENDGAME;
    }

    if (best_score + razor_margin <= alpha) {
        return 1;
    }

    return 0;
}

// Modify init_globals with proper memory checks
void init_globals(void) {
    // Initialize transposition table
    globals.transposition_table = calloc(HASH_SIZE, sizeof(TTEntry));
    if (!globals.transposition_table) {
        fprintf(stderr, "Failed to allocate transposition table\n");
        exit(1);
    }
    
    // Initialize pattern database
    pattern_db.capacity = 10000;
    pattern_db.patterns = calloc(pattern_db.capacity, sizeof(Pattern));
    if (!pattern_db.patterns) {
        fprintf(stderr, "Failed to allocate pattern database\n");
        free(globals.transposition_table);
        exit(1);
    }
    
    // Initialize endgame database
    endgame_db.capacity = 50000;
    endgame_db.entries = calloc(endgame_db.capacity, sizeof(EndgameEntry));
    if (!endgame_db.entries) {
        fprintf(stderr, "Failed to allocate endgame database\n");
        free(globals.transposition_table);
        free(pattern_db.patterns);
        exit(1);
    }
    
    // 🔥 ZERO THREADING = ZERO MUTEX INIT
    
    // Initialize other globals
    pattern_db.size = 0;
    endgame_db.size = 0;
    
    // Initialize killer moves
    for (int i = 0; i < MAX_DEPTH; i++) {
        for (int j = 0; j < KILLER_MOVES; j++) {
            globals.killer_moves[i][j][0] = -1;
            globals.killer_moves[i][j][1] = -1;
        }
    }
    
    // Initialize history table
    memset(globals.history_table, 0, sizeof(globals.history_table));
    
    // Initialize Zobrist table
    init_zobrist();
}

// Cleanup global structures - ZERO THREADING
void cleanup_globals(void) {
    free(globals.transposition_table);
    free(pattern_db.patterns);
    free(endgame_db.entries);
}

// Enhanced move ordering
void order_moves(Move* moves, int count, Board* board, int depth) {
    for (int i = 0; i < count; i++) {
        moves[i].score = 0;
        
        // History heuristic - DIRECT ACCESS
        moves[i].history_score = globals.history_table[moves[i].row][moves[i].col];
        moves[i].score += moves[i].history_score;
        
        // Killer move heuristic avec sécurité
        if (depth >= 0 && depth < MAX_DEPTH) {
            for (int j = 0; j < KILLER_MOVES; j++) {
                if (moves[i].row == globals.killer_moves[depth][j][0] && 
                    moves[i].col == globals.killer_moves[depth][j][1]) {
                    moves[i].killer_score = 1000;
                    moves[i].score += moves[i].killer_score;
                }
            }
        }
        
        // Position value based on game phase
        switch (board->phase) {
            case OPENING: 
                moves[i].score += opening_weights[moves[i].row][moves[i].col]; 
                break;
            case MIDGAME: 
                moves[i].score += midgame_weights[moves[i].row][moves[i].col]; 
                break;
            case ENDGAME: 
                moves[i].score += endgame_weights[moves[i].row][moves[i].col]; 
                break;
            default: 
                moves[i].score += position_weights[moves[i].row][moves[i].col];
        }
    }
    
    // Sort moves by score
    for (int i = 0; i < count - 1; i++) {
        for (int j = i + 1; j < count; j++) {
            if (moves[j].score > moves[i].score) {
                Move temp = moves[i];
                moves[i] = moves[j];
                moves[j] = temp;
            }
        }
    }
}

// Enhanced evaluation function
int evaluate_position(Board* board, char player, int phase) {
    int score = 0;
    char opponent = (player == 1) ? 2 : 1;
    
    // Position weights - RAPIDE
    const int (*weights)[BOARD_SIZE];
    switch (phase) {
        case OPENING: weights = opening_weights; break;
        case MIDGAME: weights = midgame_weights; break;
        case ENDGAME: weights = endgame_weights; break;
        default: weights = position_weights;
    }
    
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == player) {
                score += weights[i][j];
            } else if (board->board[i][j] == opponent) {
                score -= weights[i][j];
            }
        }
    }
    
    // 🚀 SUPPRIMER mobility/patterns/stability - TROP LENTS !
    // Garder seulement position weights
    
    return score;
}

// Enhanced mobility evaluation
int evaluate_mobility(Board* board, char player, int phase) {
    return 0;  // Mobility trop lent !
}

// Potential mobility evaluation
int evaluate_potential_mobility(Board* board, char player) {
    return 0;  // Potential mobility trop lent !
}

// Enhanced pattern evaluation
int evaluate_patterns(Board* board, char player) {
    return 0;  // Patterns trop lents !
}

// 🚀 QUIESCENCE ULTRA-SIMPLE - JUSTE ÉVALUATION !
int quiescence_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state) {
    state->quiescence_nodes++;
    
    // Simple evaluation - pas de recherche complexe
    return evaluate_position(board, player, get_phase(board));
}

// 🚀 NEGAMAX ULTRA-SIMPLE - PLUS DE COMPLEXITÉ !
int negamax(Board* board, int depth, int alpha, int beta, char player, unsigned long long hash, SearchState* state) {
    state->nodes_searched++;
    
    // Simple depth limit
    if (depth <= 0) {
        return evaluate_position(board, player, get_phase(board));
    }
    
    // Get valid moves
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    if (move_count == 0) {
        // Pass move - simple
        char opponent = (player == 1) ? 2 : 1;
        Move opponent_moves[MAX_MOVES];
        int opponent_count = get_valid_moves(board->board, opponent, opponent_moves);
        
        if (opponent_count == 0) {
            // Game over
            return evaluate_position(board, player, ENDGAME);
        } else {
            // Pass to opponent
            return -negamax(board, depth - 1, -beta, -alpha, opponent, hash, state);
        }
    }
    
    // Simple move ordering
    order_moves(moves, move_count, board, depth);
    
    int best_score = alpha;
    
    // 🚀 SIMPLE LOOP - PAS DE PRUNING COMPLEXE !
    for (int i = 0; i < move_count; i++) {
        Board new_board = *board;  // Simple copy
        make_move(new_board.board, moves[i].row, moves[i].col, player);
        
        // Simple hash update
        unsigned long long new_hash = hash;
        if (player >= 1 && player <= 2 && 
            moves[i].row >= 0 && moves[i].row < BOARD_SIZE && 
            moves[i].col >= 0 && moves[i].col < BOARD_SIZE) {
            new_hash ^= globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        }
        
        // Recursive call - SIMPLE !
        int score = -negamax(&new_board, depth - 1, -beta, -best_score, 
                            (player == 1) ? 2 : 1, new_hash, state);
        
        if (score > best_score) {
            best_score = score;
            
            // Update best move at root
            if (depth == state->depth) {
                state->best_move = moves[i];
            }
            
            // Simple alpha-beta pruning
            if (best_score >= beta) {
                update_killer_move(moves[i].row, moves[i].col, depth);
                break;
            }
        }
    }
    
    return best_score;
}

// Get game phase
int get_phase(Board* board) {
    int empty_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                empty_count++;
            }
        }
    }
    
    if (empty_count > 40) return OPENING;  // Opening
    if (empty_count > 10) return MIDGAME;  // Midgame
    return ENDGAME;  // Endgame
}

// Enhanced time management
float calculate_time_limit(Board* board) {
    return 30.0;  // Fixe - Python gère les timeouts
}

// Update history score
void update_history_score(int row, int col, int depth) {
    // DIRECT ACCESS - ZERO THREADING
    globals.history_table[row][col] += depth * depth;
}

// Update killer move - ZERO THREADING avec sécurité
void update_killer_move(int row, int col, int depth) {
    // Vérification bounds pour éviter crash
    if (depth >= 0 && depth < MAX_DEPTH && 
        row >= 0 && row < BOARD_SIZE && 
        col >= 0 && col < BOARD_SIZE) {
        for (int j = KILLER_MOVES - 1; j > 0; j--) {
            globals.killer_moves[depth][j][0] = globals.killer_moves[depth][j - 1][0];
            globals.killer_moves[depth][j][1] = globals.killer_moves[depth][j - 1][1];
        }
        globals.killer_moves[depth][0][0] = row;
        globals.killer_moves[depth][0][1] = col;
    }
}

// Enhanced pattern learning - ZERO THREADING
void learn_from_position(Board* board, int score, int success) {
    // Vide - pattern learning trop lent
}

// Enhanced endgame detection
int is_endgame(Board* board) {
    int empty_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) empty_count++;
        }
    }
    
    // Critères simples et rapides
    if (empty_count <= 8) return 1;  // Endgame sûr
    
    // 🚀 SUPPRIMER get_valid_moves double - TROP LENT !
    // Garder seulement le comptage empty_count
    
    return 0;
}

// Update pattern success rate
void update_pattern_success(Pattern* pattern, int success) {
    // Vide - pattern updates trop lents
}

// 🔥 RASPBERRY PI SIMPLE - Aspiration window = simple negamax
int aspiration_window_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state) {
    // Direct negamax call - pas de window complexe pour éviter crashes
    return negamax(board, depth, alpha, beta, player, board->hash, state);
}

// Compress endgame database
void compress_endgame_db(void) {
    // Vide - endgame DB trop lent
}

// 🔥 PLUS DE PARALLEL SEARCH - RASPBERRY PI SÉQUENTIEL

// Add function to get adjusted search depth
int get_search_depth(Board* board, int max_depth) {
    int empty_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) empty_count++;
        }
    }
    
    // 🔥 RASPBERRY PI STABLE - PAS DE CRASH :
    if (empty_count <= 4) {
        max_depth = 16;                        // 🔥 Endgame stable RPi
    } else if (empty_count <= 8) {
        max_depth = 14;                        // 🔥 Late game stable RPi
    } else if (empty_count <= 12) {
        max_depth = 12;                        // 🔥 Midgame stable RPi
    } else if (empty_count <= 20) {
        max_depth = 10;                        // 🔥 Early midgame stable RPi
    } else if (empty_count <= 30) {
        max_depth = 8;                         // 🔥 Opening stable RPi
    } else {
        max_depth = 6;                         // 🔥 Très early stable RPi
    }
    
    return max_depth;
}

// Modify get_best_move to use caching and adjusted depth
Move get_best_move(Board* board, char player, int max_depth) {
    // Check cache first
    for (int i = 0; i < 1000; i++) {
        if (move_cache[i].hash == board->hash) {
            // Cache hit - return cached move
            return move_cache[i].best_move;
        }
    }
    
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    if (move_count == 0) {
        Move no_move = {-1, -1};
        return no_move;
    }
    
         // Initialize search state
     SearchState state;
     state.depth = get_search_depth(board, max_depth);  // Use adjusted depth
     state.start_time = time(NULL);
     state.time_limit = 30;  // 🚀 Fixe au lieu de calculate_time_limit LENT !
     state.nodes_searched = 0;
     state.quiescence_nodes = 0;
    
    // Order moves avec depth sécurisé
    int safe_depth = (state.depth >= 0 && state.depth < MAX_DEPTH) ? state.depth : 0;
    order_moves(moves, move_count, board, safe_depth);
    
    // 🔥 RASPBERRY PI ULTRA SIMPLE - ZERO PRINTF ZERO CRASH
    int best_score = -9999;
    Move best_move = moves[0];
    
    // Recherche séquentielle SIMPLE - pas d'aspiration window pour éviter crashes
    for (int i = 0; i < move_count; i++) {
        Board temp_board = *board;
        make_move(temp_board.board, moves[i].row, moves[i].col, player);
        
        // Calcul du hash pour la nouvelle position avec sécurité
        unsigned long long new_hash = board->hash;
        if (player >= 1 && player <= 2 && 
            moves[i].row >= 0 && moves[i].row < BOARD_SIZE && 
            moves[i].col >= 0 && moves[i].col < BOARD_SIZE) {
            new_hash ^= globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        }
        
        // Recherche SIMPLE negamax direct
        int score = -negamax(&temp_board, state.depth - 1, -9999, 9999, 
                            (player == 1) ? 2 : 1, new_hash, &state);
        
        if (score > best_score) {
            best_score = score;
            best_move = moves[i];
        }
    }
    
    // Cache the result
    for (int i = 999; i > 0; i--) {
        move_cache[i] = move_cache[i-1];
    }
    move_cache[0].hash = board->hash;
    move_cache[0].best_move = best_move;
    move_cache[0].timestamp = time(NULL);
    
    return best_move;
}

// Python interface
static PyObject* py_get_best_move(PyObject* self, PyObject* args) {
    PyObject* board_obj;
    int player;
    int max_depth;
    
    if (!PyArg_ParseTuple(args, "Oii", &board_obj, &player, &max_depth)) {
        return NULL;
    }
    
    // Convert Python board to C board
    Board board;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            PyObject* cell = PyList_GetItem(PyList_GetItem(board_obj, i), j);
            if (cell == Py_None) {
                board.board[i][j] = 0;
            } else {
                const char* value = PyUnicode_AsUTF8(cell);
                board.board[i][j] = (value[0] == 'B') ? 1 : 2;
            }
        }
    }
    
    // Calculate hash for current board position
    unsigned long long board_hash = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board.board[i][j] != 0) {
                board_hash ^= globals.zobrist_table[i][j][board.board[i][j] - 1];
            }
        }
    }
    board.hash = board_hash;
    
    // Get game phase
    board.phase = get_phase(&board);
    
    // Get best move
    Move best_move = get_best_move(&board, player, max_depth);
    
    // Return result as tuple (row, col)
    return Py_BuildValue("(ii)", best_move.row, best_move.col);
}

static PyMethodDef OthelloAIMethods[] = {
    {"get_best_move", py_get_best_move, METH_VARARGS, "Get the best move for the current position"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef othello_ai_module = {
    PyModuleDef_HEAD_INIT,
    "othello_ai",
    "Othello AI implementation in C",
    -1,
    OthelloAIMethods
};

static void cleanup_module(void);

PyMODINIT_FUNC PyInit_othello_ai(void) {
    init_globals();
    PyObject* module = PyModule_Create(&othello_ai_module);
    if (module == NULL) {
        cleanup_globals();
        return NULL;
    }
    
    // Register cleanup function to be called on module exit
    if (Py_AtExit(cleanup_module) != 0) {
        Py_DECREF(module);
        cleanup_globals();
        return NULL;
    }
    
    return module;
}

// Module cleanup
static void cleanup_module(void) {
    cleanup_globals();
} 