#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <pthread.h>
#include <float.h>

// Compatibilité multi-plateforme pour threading
#ifdef _WIN32
    #include <windows.h>
    #define pthread_mutex_t CRITICAL_SECTION
    #define pthread_mutex_init(m, a) InitializeCriticalSection(m)
    #define pthread_mutex_destroy(m) DeleteCriticalSection(m)
    #define pthread_mutex_lock(m) EnterCriticalSection(m)
    #define pthread_mutex_unlock(m) LeaveCriticalSection(m)
#else
    #include <pthread.h>
#endif

#define BOARD_SIZE 8
#define MAX_DEPTH 64
#define MAX_MOVES 64
#define HASH_SIZE 2000000
#define MAX_PATTERNS 500
#define MAX_PATTERN_SIZE 12
#define MAX_ENDGAME_DB 500000
#define MAX_THREADS 4
#define ASPIRATION_WINDOW 50
#define QUIESCENCE_DEPTH 3
#define KILLER_MOVES 2
#define NULL_MOVE_R_OPENING 3
#define NULL_MOVE_R_MIDGAME 2
#define NULL_MOVE_R_ENDGAME 1
#define LMR_MIN_DEPTH 3
#define FUTILITY_MARGIN_OPENING 150
#define FUTILITY_MARGIN_MIDGAME 200
#define FUTILITY_MARGIN_ENDGAME 100
#define RAZOR_MARGIN_OPENING 300
#define RAZOR_MARGIN_MIDGAME 400
#define RAZOR_MARGIN_ENDGAME 200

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

// Thread-safe global variables
static struct {
    TTEntry* transposition_table;
    int killer_moves[MAX_DEPTH][KILLER_MOVES][2];
    int history_table[BOARD_SIZE][BOARD_SIZE];
    unsigned long long zobrist_table[BOARD_SIZE][BOARD_SIZE][2];
    int nodes_searched;
    int defensive_mode;
    float defensive_threshold;
    pthread_mutex_t mutex;
} globals;

// Dynamic pattern database
static struct {
    Pattern* patterns;
    int size;
    int capacity;
    pthread_mutex_t mutex;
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
    int size;game
    int capacity;
    pthread_mutex_t mutex;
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
    .base_time = 5.0,
    .phase_multipliers = {1.0, 1.2, 1.5},  // Opening, Midgame, Endgame
    .complexity_multiplier = 0.1,
    .critical_position_multiplier = 1.5,
    .min_time = 1,
    .max_time = 30,
    .learning_rate = 0.1
};

// Move cache structure
static struct {
    unsigned long long hash;
    Move best_move;
    time_t timestamp;
} move_cache[1000];

// Endgame database structure
static struct {
    EndgameEntry* entries;
    int size;
    int capacity;
    pthread_mutex_t mutex;
} endgame_db;

// Thread-specific search state
typedef struct {
    Board board;
    int depth;
    int alpha;
    int beta;
    char player;
    unsigned long long hash;
    SearchState* state;
    int result;
} ThreadData;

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
    srand(time(NULL));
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
    
    // Initialize mutexes with error checking
    int ret = pthread_mutex_init(&globals.mutex, NULL);
    if (ret != 0) {
        fprintf(stderr, "Failed to initialize globals mutex: %s\n", strerror(ret));
        cleanup_globals();
        exit(1);
    }
    
    ret = pthread_mutex_init(&pattern_db.mutex, NULL);
    if (ret != 0) {
        fprintf(stderr, "Failed to initialize pattern_db mutex: %s\n", strerror(ret));
        cleanup_globals();
        exit(1);
    }
    
    ret = pthread_mutex_init(&endgame_db.mutex, NULL);
    if (ret != 0) {
        fprintf(stderr, "Failed to initialize endgame_db mutex: %s\n", strerror(ret));
        cleanup_globals();
        exit(1);
    }
    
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

// Cleanup global structures
void cleanup_globals(void) {
    free(globals.transposition_table);
    pthread_mutex_destroy(&globals.mutex);
    
    // Cleanup pattern database
    free(pattern_db.patterns);
    pthread_mutex_destroy(&pattern_db.mutex);
    
    // Cleanup endgame database
    free(endgame_db.entries);
    pthread_mutex_destroy(&endgame_db.mutex);
}

// Enhanced move ordering
void order_moves(Move* moves, int count, Board* board, int depth) {
    for (int i = 0; i < count; i++) {
        moves[i].score = 0;
        
        // History heuristic
        pthread_mutex_lock(&globals.mutex);
        moves[i].history_score = globals.history_table[moves[i].row][moves[i].col];
        pthread_mutex_unlock(&globals.mutex);
        moves[i].score += moves[i].history_score;
        
        // Killer move heuristic
        for (int j = 0; j < KILLER_MOVES; j++) {
            if (moves[i].row == globals.killer_moves[depth][j][0] && 
                moves[i].col == globals.killer_moves[depth][j][1]) {
                moves[i].killer_score = 1000;
                moves[i].score += moves[i].killer_score;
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
    
    // Phase-dependent evaluation - declare variables for weight access
    const int (*weights)[BOARD_SIZE];
    switch (phase) {
        case OPENING: weights = opening_weights; break;
        case MIDGAME: weights = midgame_weights; break;
        case ENDGAME: weights = endgame_weights; break;
        default: weights = position_weights;
    }
    
    // Position evaluation with enhanced corner control
    int corners[4][2] = {{0,0}, {0,7}, {7,0}, {7,7}};
    int corner_control = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == player) {
                score += weights[i][j];
                // Check if near corner
                for (int c = 0; c < 4; c++) {
                    if (abs(i - corners[c][0]) <= 1 && abs(j - corners[c][1]) <= 1) {
                        corner_control++;
                    }
                }
            } else if (board->board[i][j] == opponent) {
                score -= weights[i][j];
                // Penalize opponent's corner control
                for (int c = 0; c < 4; c++) {
                    if (abs(i - corners[c][0]) <= 1 && abs(j - corners[c][1]) <= 1) {
                        corner_control--;
                    }
                }
            }
        }
    }
    
    // Enhanced corner control scoring
    score += corner_control * (phase == ENDGAME ? 50 : 30);
    
    // Mobility evaluation with phase-dependent weights
    Move moves[MAX_MOVES];
    int player_moves = get_valid_moves(board->board, player, moves);
    int opponent_moves = get_valid_moves(board->board, opponent, moves);
    
    int mobility_weight;
    switch (phase) {
        case OPENING: mobility_weight = 25; break;
        case MIDGAME: mobility_weight = 20; break;
        case ENDGAME: mobility_weight = 15; break;
        default: mobility_weight = 20;
    }
    
    score += (player_moves - opponent_moves) * mobility_weight;
    
    // Enhanced potential mobility
    int player_potential = 0;
    int opponent_potential = 0;
    int player_stable = 0;
    int opponent_stable = 0;
    
    for (int row = 0; row < BOARD_SIZE; row++) {
        for (int col = 0; col < BOARD_SIZE; col++) {
            if (board->board[row][col] == 0) {
                // Check adjacent pieces for potential mobility
                for (int dr = -1; dr <= 1; dr++) {
                    for (int dc = -1; dc <= 1; dc++) {
                        if (dr == 0 && dc == 0) continue;
                        
                        int r = row + dr;
                        int c = col + dc;
                        
                        if (is_valid_position(r, c)) {
                            if (board->board[r][c] == player) {
                                player_potential++;
                            } else if (board->board[r][c] == opponent) {
                                opponent_potential++;
                            }
                        }
                    }
                }
            } else {
                // Check for stable pieces
                char piece = board->board[row][col];
                int is_stable = 1;
                
                // Check if piece is stable (can't be flipped)
                for (int dr = -1; dr <= 1; dr++) {
                    for (int dc = -1; dc <= 1; dc++) {
                        if (dr == 0 && dc == 0) continue;
                        
                        int r = row + dr;
                        int c = col + dc;
                        int found_opponent = 0;
                        
                        while (is_valid_position(r, c)) {
                            if (board->board[r][c] == 0) {
                                is_stable = 0;
                                break;
                            }
                            if (board->board[r][c] != piece) {
                                found_opponent = 1;
                            }
                            if (found_opponent && board->board[r][c] == piece) {
                                is_stable = 0;
                                break;
                            }
                            r += dr;
                            c += dc;
                        }
                        if (!is_stable) break;
                    }
                    if (!is_stable) break;
                }
                
                if (is_stable) {
                    if (piece == player) {
                        player_stable++;
                    } else {
                        opponent_stable++;
                    }
                }
            }
        }
    }
    
    // Add potential mobility and stability scores
    score += (player_potential - opponent_potential) * 8;
    score += (player_stable - opponent_stable) * (phase == ENDGAME ? 100 : 50);
    
    // Pattern recognition with enhanced scoring
    score += evaluate_patterns(board, player) * (1.0 + (phase == ENDGAME ? 0.5 : 0.0));
    
    return score;
}

// Enhanced mobility evaluation
int evaluate_mobility(Board* board, char player, int phase) {
    Move moves[MAX_MOVES];
    int player_moves = get_valid_moves(board->board, player, moves);
    int opponent_moves = get_valid_moves(board->board, (player == 1) ? 2 : 1, moves);
    
    // Phase-dependent mobility weights
    int weight = (phase == OPENING) ? 20 : (phase == MIDGAME) ? 15 : 10;
    
    return (player_moves - opponent_moves) * weight;
}

// Potential mobility evaluation
int evaluate_potential_mobility(Board* board, char player) {
    char opponent = (player == 1) ? 2 : 1;
    int player_potential = 0;
    int opponent_potential = 0;
    
    for (int row = 0; row < BOARD_SIZE; row++) {
        for (int col = 0; col < BOARD_SIZE; col++) {
            if (board->board[row][col] == 0) {
                // Check adjacent pieces
                for (int dr = -1; dr <= 1; dr++) {
                    for (int dc = -1; dc <= 1; dc++) {
                        if (dr == 0 && dc == 0) continue;
                        
                        int r = row + dr;
                        int c = col + dc;
                        
                        if (is_valid_position(r, c)) {
                            if (board->board[r][c] == player) {
                                player_potential++;
                            } else if (board->board[r][c] == opponent) {
                                opponent_potential++;
                            }
                        }
                    }
                }
            }
        }
    }
    
    return (player_potential - opponent_potential) * 5;
}

// Enhanced pattern evaluation
int evaluate_patterns(Board* board, char player) {
    int score = 0;
    char opponent = (player == 1) ? 2 : 1;
    
    pthread_mutex_lock(&pattern_db.mutex);
    for (int p = 0; p < pattern_db.size; p++) {
        Pattern* pattern = &pattern_db.patterns[p];
        int match = 1;
        
        for (int i = 0; i < pattern->size; i++) {
            int row = pattern->positions[i][0];
            int col = pattern->positions[i][1];
            
            if (board->board[row][col] != opponent) {
                match = 0;
                break;
            }
        }
        
        if (match) {
            // Weight pattern by success rate
            score += pattern->score * (1.0 + pattern->success_rate);
        }
    }
    pthread_mutex_unlock(&pattern_db.mutex);
    
    return score;
}

// Quiescence search implementation
int quiescence_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state) {
    state->quiescence_nodes++;
    
    int stand_pat = evaluate_position(board, player, get_phase(board));
    
    if (stand_pat >= beta) {
        return beta;
    }
    
    if (alpha < stand_pat) {
        alpha = stand_pat;
    }
    
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    for (int i = 0; i < move_count; i++) {
        Board new_board;
        memcpy(&new_board, board, sizeof(Board));
        make_move(new_board.board, moves[i].row, moves[i].col, player);
        
        int score = -quiescence_search(&new_board, depth - 1, -beta, -alpha, (player == 1) ? 2 : 1, state);
        
        if (score >= beta) {
            return beta;
        }
        
        if (score > alpha) {
            alpha = score;
        }
    }
    
    return alpha;
}

// Enhanced negamax with improved pruning
int negamax(Board* board, int depth, int alpha, int beta, char player, unsigned long long hash, SearchState* state) {
    // Check time limit
    if (time(NULL) - state->start_time > state->time_limit) {
        return alpha;
    }
    
    state->nodes_searched++;
    
    // Check transposition table
    TTEntry* entry = &globals.transposition_table[hash % HASH_SIZE];
    if (entry->hash == hash && entry->depth >= depth) {
        if (entry->flag == 'E') return entry->score;
        if (entry->flag == 'L' && entry->score <= alpha) return alpha;
        if (entry->flag == 'U' && entry->score >= beta) return beta;
    }
    
    // Check if game is over
    if (is_endgame(board)) {
        int score = evaluate_position(board, player, ENDGAME);
        entry->hash = hash;
        entry->depth = depth;
        entry->score = score;
        entry->flag = 'E';
        return score;
    }
    
    // Get valid moves
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    if (move_count == 0) {
        // Pass move
        Board new_board;
        memcpy(&new_board, board, sizeof(Board));
        new_board.hash = hash;
        int score = -negamax(&new_board, depth, -beta, -alpha, (player == 1) ? 2 : 1, hash, state);
        return score;
    }
    
    // Order moves
    order_moves(moves, move_count, board, depth);
    
    int best_score = -9999;
    int original_alpha = alpha;
    int phase = get_phase(board);
    
    for (int i = 0; i < move_count; i++) {
        Board new_board;
        memcpy(&new_board, board, sizeof(Board));
        make_move(new_board.board, moves[i].row, moves[i].col, player);
        new_board.hash = hash ^ globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        
        int score;
        
        // Enhanced pruning
        if (i == 0) {
            // Full window search for first move
            score = -negamax(&new_board, depth - 1, -beta, -alpha, (player == 1) ? 2 : 1, new_board.hash, state);
        } else {
            // Null window search with enhanced pruning
            if (should_prune(board, depth, alpha, beta, best_score, phase)) {
                continue;
            }
            
            // Late move reduction
            if (i > 3 && depth >= LMR_MIN_DEPTH) {
                score = -negamax(&new_board, depth - 2, -(alpha + 1), -alpha, (player == 1) ? 2 : 1, new_board.hash, state);
                if (score > alpha) {
                    score = -negamax(&new_board, depth - 1, -(alpha + 1), -alpha, (player == 1) ? 2 : 1, new_board.hash, state);
                }
            } else {
                score = -negamax(&new_board, depth - 1, -(alpha + 1), -alpha, (player == 1) ? 2 : 1, new_board.hash, state);
            }
            
            if (score > alpha && score < beta) {
                score = -negamax(&new_board, depth - 1, -beta, -alpha, (player == 1) ? 2 : 1, new_board.hash, state);
            }
        }
        
        if (score > best_score) {
            best_score = score;
            if (score > alpha) {
                alpha = score;
                if (alpha >= beta) {
                    // Update killer moves and history
                    update_killer_move(moves[i].row, moves[i].col, depth);
                    update_history_score(moves[i].row, moves[i].col, depth);
                    break;
                }
            }
        }
    }
    
    // Update transposition table
    entry->hash = hash;
    entry->depth = depth;
    entry->score = best_score;
    if (best_score <= original_alpha) {
        entry->flag = 'U';
    } else if (best_score >= beta) {
        entry->flag = 'L';
    } else {
        entry->flag = 'E';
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
    int empty_count = 0;
    int complexity = 0;
    
    // Calculate position complexity
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                empty_count++;
                // Enhanced complexity calculation
                for (int di = -1; di <= 1; di++) {
                    for (int dj = -1; dj <= 1; dj++) {
                        if (di == 0 && dj == 0) continue;
                        int ni = i + di;
                        int nj = j + dj;
                        if (is_valid_position(ni, nj)) {
                            if (board->board[ni][nj] != 0) {
                                complexity++;
                            }
                            // Add diagonal complexity
                            if (di != 0 && dj != 0) {
                                complexity += 2;
                            }
                        }
                    }
                }
            }
        }
    }
    
    // Dynamic time calculation
    float time = time_manager.base_time;
    
    // Phase-based multiplier
    int phase = get_phase(board);
    time *= time_manager.phase_multipliers[phase];
    
    // Complexity-based adjustment
    time *= (1.0 + (complexity / 100.0) * time_manager.complexity_multiplier);
    
    // Critical position handling
    if (empty_count <= 10) {
        time *= time_manager.critical_position_multiplier;
    }
    
    // Ensure time is within bounds
    time = fmax(time_manager.min_time, fmin(time, time_manager.max_time));
    
    return time;
}

// Update history score
void update_history_score(int row, int col, int depth) {
    pthread_mutex_lock(&globals.mutex);
    globals.history_table[row][col] += depth * depth;
    pthread_mutex_unlock(&globals.mutex);
}

// Update killer move
void update_killer_move(int row, int col, int depth) {
    pthread_mutex_lock(&globals.mutex);
    for (int j = KILLER_MOVES - 1; j > 0; j--) {
        globals.killer_moves[depth][j][0] = globals.killer_moves[depth][j - 1][0];
        globals.killer_moves[depth][j][1] = globals.killer_moves[depth][j - 1][1];
    }
    globals.killer_moves[depth][0][0] = row;
    globals.killer_moves[depth][0][1] = col;
    pthread_mutex_unlock(&globals.mutex);
}

// Enhanced pattern learning
void learn_from_position(Board* board, int score, int success) {
    pthread_mutex_lock(&pattern_db.mutex);
    
    int phase = get_phase(board);
    int complexity = 0;
    
    // Calculate position complexity
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                for (int di = -1; di <= 1; di++) {
                    for (int dj = -1; dj <= 1; dj++) {
                        if (di == 0 && dj == 0) continue;
                        int ni = i + di;
                        int nj = j + dj;
                        if (is_valid_position(ni, nj) && board->board[ni][nj] != 0) {
                            complexity++;
                        }
                    }
                }
            }
        }
    }
    
    // Update existing patterns
    for (int p = 0; p < pattern_db.size; p++) {
        Pattern* pattern = &pattern_db.patterns[p];
        int match = 1;
        
        for (int i = 0; i < pattern->size; i++) {
            int row = pattern->positions[i][0];
            int col = pattern->positions[i][1];
            
            if (board->board[row][col] != board->board[pattern->positions[0][0]][pattern->positions[0][1]]) {
                match = 0;
                break;
            }
        }
        
        if (match) {
            pattern->frequency++;
            pattern->success_rate = (pattern->success_rate * (pattern->frequency - 1) + success) / pattern->frequency;
            pattern->win_rate = (pattern->win_rate * (pattern->frequency - 1) + (score > 0 ? 1.0 : 0.0)) / pattern->frequency;
            pattern->last_used = time(NULL);
            
            // Update phase-specific success
            if (pattern->phase == phase) {
                pattern->score += success * 10;
            }
        }
    }
    
    // Add new pattern if we have space
    if (pattern_db.size < MAX_PATTERNS) {
        Pattern new_pattern;
        // Initialize new pattern based on current position
        new_pattern.size = 0;
        new_pattern.score = score;
        new_pattern.frequency = 1;
        new_pattern.success_rate = success ? 1.0 : 0.0;
        new_pattern.phase = phase;
        new_pattern.complexity = 0;
        new_pattern.win_rate = (score > 0) ? 1.0 : 0.0;
        new_pattern.last_used = time(NULL);
        
        // Initialize positions array (simplified - take key positions)
        int pos_count = 0;
        for (int i = 0; i < BOARD_SIZE && pos_count < MAX_PATTERN_SIZE; i++) {
            for (int j = 0; j < BOARD_SIZE && pos_count < MAX_PATTERN_SIZE; j++) {
                if (board->board[i][j] != 0) {
                    new_pattern.positions[pos_count][0] = i;
                    new_pattern.positions[pos_count][1] = j;
                    pos_count++;
                    if (pos_count >= 8) break;  // Limit pattern size
                }
            }
            if (pos_count >= 8) break;
        }
        new_pattern.size = pos_count;
        
        pattern_db.patterns[pattern_db.size++] = new_pattern;
    }
    
    pthread_mutex_unlock(&pattern_db.mutex);
}

// Enhanced endgame detection
int is_endgame(Board* board) {
    int empty_count = 0;
    int total_moves = 0;
    
    // Count empty squares
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                empty_count++;
            }
        }
    }
    
    // Multiple criteria for endgame detection
    if (empty_count <= 8) {
        return 1;  // Definitely endgame
    }
    
    if (empty_count <= 12) {
        // Check mobility - if very limited moves, it's endgame
        Move moves[MAX_MOVES];
        int player1_moves = get_valid_moves(board->board, 1, moves);
        int player2_moves = get_valid_moves(board->board, 2, moves);
        total_moves = player1_moves + player2_moves;
        
        // If total mobility is very low, consider it endgame
        if (total_moves <= 6) {
            return 1;
        }
        
        // Check for position stability - many stable pieces means endgame
        int stable_pieces = 0;
        for (int i = 0; i < BOARD_SIZE; i++) {
            for (int j = 0; j < BOARD_SIZE; j++) {
                if (board->board[i][j] != 0) {
                    // Check if piece is in corner or edge and likely stable
                    if ((i == 0 || i == 7) && (j == 0 || j == 7)) {
                        stable_pieces += 3;  // Corners are very stable
                    } else if (i == 0 || i == 7 || j == 0 || j == 7) {
                        stable_pieces += 1;  // Edges are somewhat stable
                    }
                }
            }
        }
        
        // If more than half the pieces are in stable positions
        if (stable_pieces > (64 - empty_count) / 2) {
            return 1;
        }
    }
    
    // Check for forced endgame sequences
    if (empty_count <= 15) {
        // If one player has very few moves compared to empty squares
        Move moves[MAX_MOVES];
        int player1_moves = get_valid_moves(board->board, 1, moves);
        int player2_moves = get_valid_moves(board->board, 2, moves);
        
        if (player1_moves <= 2 || player2_moves <= 2) {
            return 1;  // Limited mobility indicates endgame
        }
    }
    
    return 0;  // Not endgame yet
}

// Update pattern success rate
void update_pattern_success(Pattern* pattern, int success) {
    pattern->frequency++;
    pattern->success_rate = (pattern->success_rate * (pattern->frequency - 1) + success) / pattern->frequency;
    pattern->last_used = time(NULL);
}

// Aspiration window search implementation
int aspiration_window_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state) {
    int window = ASPIRATION_WINDOW;
    int best_score = -9999;
    int current_alpha = alpha;
    int current_beta = beta;
    
    while (current_alpha <= current_beta) {
        int score = negamax(board, depth, current_alpha, current_beta, player, board->hash, state);
        
        if (score <= current_alpha) {
            // Fail low - expand window downward
            current_alpha = alpha;
            current_beta = score + window;
        } else if (score >= current_beta) {
            // Fail high - expand window upward
            current_alpha = score - window;
            current_beta = beta;
        } else {
            // Score within window
            return score;
        }
        
        window *= 2;  // Exponentially expand window
        
        // Prevent infinite loop
        if (window > 10000) {
            return negamax(board, depth, alpha, beta, player, board->hash, state);
        }
    }
    
    return best_score;
}

// Compress endgame database
void compress_endgame_db(void) {
    pthread_mutex_lock(&endgame_db.mutex);
    
    // Sort by timestamp
    for (int i = 0; i < endgame_db.size - 1; i++) {
        for (int j = i + 1; j < endgame_db.size; j++) {
            if (endgame_db.entries[i].timestamp > endgame_db.entries[j].timestamp) {
                EndgameEntry temp = endgame_db.entries[i];
                endgame_db.entries[i] = endgame_db.entries[j];
                endgame_db.entries[j] = temp;
            }
        }
    }
    
    // Remove oldest entries if database is full
    if (endgame_db.size > endgame_db.capacity * 0.9) {
        endgame_db.size = endgame_db.capacity * 0.8;
    }
    
    pthread_mutex_unlock(&endgame_db.mutex);
}

// Parallel search implementation  
void* parallel_search_thread(void* arg) {
    ThreadData* data = (ThreadData*)arg;
    if (!data) {
        fprintf(stderr, "Invalid thread data\n");
        return NULL;
    }
    
    data->result = negamax(&data->board, data->depth, data->alpha, data->beta, 
                          data->player, data->hash, data->state);
    return NULL;
}

// Add function to get adjusted search depth
int get_search_depth(Board* board, int max_depth) {
    int empty_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) empty_count++;
        }
    }
    
    // Reduce search depth for non-critical positions
    if (empty_count > 40) return max_depth - 1;  // Opening
    if (empty_count > 10) return max_depth - 1;  // Midgame
    return max_depth;  // Endgame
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
    state.time_limit = calculate_time_limit(board);
    state.nodes_searched = 0;
    state.quiescence_nodes = 0;
    
    // Order moves
    order_moves(moves, move_count, board, max_depth);
    
    // Create thread data
    ThreadData thread_data[MAX_THREADS];
    pthread_t threads[MAX_THREADS];
    int active_threads = 0;
    
    // Start parallel search for top moves with error handling
    for (int i = 0; i < move_count && i < MAX_THREADS; i++) {
        thread_data[i].board = *board;
        make_move(thread_data[i].board.board, moves[i].row, moves[i].col, player);
        thread_data[i].depth = state.depth - 1;
        thread_data[i].alpha = -9999;
        thread_data[i].beta = 9999;
        thread_data[i].player = (player == 1) ? 2 : 1;
        thread_data[i].hash = board->hash ^ globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        thread_data[i].state = &state;
        
        int ret = pthread_create(&threads[i], NULL, parallel_search_thread, &thread_data[i]);
        if (ret != 0) {
            fprintf(stderr, "Failed to create thread %d: %s\n", i, strerror(ret));
            // Clean up previously created threads
            for (int j = 0; j < i; j++) {
                pthread_join(threads[j], NULL);
            }
            return moves[0];  // Return first move as fallback
        }
        active_threads++;
    }
    
    // Wait for all threads to complete with error handling
    for (int i = 0; i < active_threads; i++) {
        int ret = pthread_join(threads[i], NULL);
        if (ret != 0) {
            fprintf(stderr, "Failed to join thread %d: %s\n", i, strerror(ret));
        }
    }
    
    // Find best move from thread results
    int best_score = -9999;
    Move best_move = moves[0];
    
    for (int i = 0; i < active_threads; i++) {
        if (-thread_data[i].result > best_score) {
            best_score = -thread_data[i].result;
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