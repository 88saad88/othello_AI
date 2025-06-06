#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>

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
#define MAX_PATTERNS 200
#define MAX_PATTERN_SIZE 10
#define MAX_ENDGAME_DB 200000
#define MAX_THREADS 4
#define ASPIRATION_WINDOW 50
#define QUIESCENCE_DEPTH 3
#define KILLER_MOVES 2
#define NULL_MOVE_R 2  // Null move reduction
#define LMR_MIN_DEPTH 4  // Minimum depth for late move reduction
#define FUTILITY_MARGIN 100  // Futility pruning margin
#define RAZOR_MARGIN 200  // Razor pruning margin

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

// Enhanced pattern structure
typedef struct {
    int positions[MAX_PATTERN_SIZE][2];
    int size;
    int score;
    int frequency;  // For learning
    float success_rate;  // For learning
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
    int size;
    int capacity;
    pthread_mutex_t mutex;
} endgame_db;

// Enhanced position weights for different game phases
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
    {10, -5, 5, 3, 3, 5, -5, 10},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {5, -5, 3, 3, 3, 3, -5, 5},
    {10, -5, 5, 3, 3, 5, -5, 10},
    {-10, -20, -5, -5, -5, -5, -20, -10},
    {100, -10, 10, 5, 5, 10, -10, 100}
};

static const int endgame_weights[BOARD_SIZE][BOARD_SIZE] = {
    {200, -20, 20, 10, 10, 20, -20, 200},
    {-20, -40, -10, -10, -10, -10, -40, -20},
    {20, -10, 20, 10, 10, 20, -10, 20},
    {10, -10, 10, 10, 10, 10, -10, 10},
    {10, -10, 10, 10, 10, 10, -10, 10},
    {20, -10, 20, 10, 10, 20, -10, 20},
    {-20, -40, -10, -10, -10, -10, -40, -20},
    {200, -20, 20, 10, 10, 20, -20, 200}
};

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

// Initialize global structures
void init_globals(void) {
    // Initialize transposition table
    globals.transposition_table = calloc(HASH_SIZE, sizeof(TTEntry));
    if (!globals.transposition_table) {
        fprintf(stderr, "Failed to allocate transposition table\n");
        exit(1);
    }
    
    // Initialize killer moves
    for (int i = 0; i < MAX_DEPTH; i++) {
        for (int j = 0; j < KILLER_MOVES; j++) {
            globals.killer_moves[i][j][0] = -1;
            globals.killer_moves[i][j][1] = -1;
        }
    }
    
    // Initialize history table
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            globals.history_table[i][j] = 0;
        }
    }
    
    // Initialize Zobrist table
    init_zobrist();
    
    // Initialize mutex
    pthread_mutex_init(&globals.mutex, NULL);
}

// Cleanup global structures
void cleanup_globals(void) {
    free(globals.transposition_table);
    pthread_mutex_destroy(&globals.mutex);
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
        const int* weights;
        switch (board->phase) {
            case OPENING: weights = (int*)opening_weights; break;
            case MIDGAME: weights = (int*)midgame_weights; break;
            case ENDGAME: weights = (int*)endgame_weights; break;
            default: weights = (int*)position_weights;
        }
        moves[i].score += weights[moves[i].row * BOARD_SIZE + moves[i].col];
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
    
    // Phase-dependent evaluation
    const int* weights;
    switch (phase) {
        case OPENING: weights = (int*)opening_weights; break;
        case MIDGAME: weights = (int*)midgame_weights; break;
        case ENDGAME: weights = (int*)endgame_weights; break;
        default: weights = (int*)position_weights;
    }
    
    // Position evaluation
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == player) {
                score += weights[i * BOARD_SIZE + j];
            } else if (board->board[i][j] == opponent) {
                score -= weights[i * BOARD_SIZE + j];
            }
        }
    }
    
    // Mobility evaluation
    Move moves[MAX_MOVES];
    int player_moves = get_valid_moves(board->board, player, moves);
    int opponent_moves = get_valid_moves(board->board, opponent, moves);
    
    // Phase-dependent mobility weights
    int mobility_weight = (phase == OPENING) ? 20 : (phase == MIDGAME) ? 15 : 10;
    score += (player_moves - opponent_moves) * mobility_weight;
    
    // Potential mobility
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
    
    score += (player_potential - opponent_potential) * 5;
    
    // Corner control
    int corners[4][2] = {{0,0}, {0,7}, {7,0}, {7,7}};
    for (int i = 0; i < 4; i++) {
        if (board->board[corners[i][0]][corners[i][1]] == player) {
            score += (phase == ENDGAME) ? 200 : 100;
        } else if (board->board[corners[i][0]][corners[i][1]] == opponent) {
            score -= (phase == ENDGAME) ? 200 : 100;
        }
    }
    
    // Pattern recognition
    score += evaluate_patterns(board, player);
    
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

// Enhanced negamax with aspiration windows
int aspiration_window_search(Board* board, int depth, int alpha, int beta, char player, SearchState* state) {
    int window = ASPIRATION_WINDOW;
    int best_score = -9999;
    int current_alpha = alpha;
    int current_beta = beta;
    
    while (current_alpha <= current_beta) {
        int score = negamax(board, depth, current_alpha, current_beta, player, board->hash, state);
        
        if (score <= current_alpha) {
            current_alpha = alpha;
            current_beta = score + window;
        } else if (score >= current_beta) {
            current_alpha = score - window;
            current_beta = beta;
        } else {
            return score;
        }
        
        window *= 2;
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

// Calculate time limit based on position
float calculate_time_limit(Board* board) {
    int empty_count = 0;
    int complexity = 0;
    
    // Count empty squares and calculate position complexity
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                empty_count++;
                // Calculate complexity based on adjacent pieces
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
    
    // Base time calculation
    float base_time = 30.0;  // Increased base time to 30 seconds
    
    // Adjust time based on game phase and complexity
    float time_multiplier = 1.0;
    switch (board->phase) {
        case OPENING:
            time_multiplier = 0.8 + (complexity / 100.0);
            break;
        case MIDGAME:
            time_multiplier = 1.2 + (complexity / 50.0);
            break;
        case ENDGAME:
            time_multiplier = empty_count <= 5 ? 2.0 : 1.5;
            break;
    }
    
    // Add buffer for critical positions
    if (empty_count <= 10) {
        time_multiplier *= 1.5;  // More time in endgame
    }
    
    return base_time * time_multiplier;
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

// Learn from position
void learn_from_position(Board* board, int score, int success) {
    pthread_mutex_lock(&pattern_db.mutex);
    
    // Update pattern success rates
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
        }
    }
    
    pthread_mutex_unlock(&pattern_db.mutex);
}

// Check if position is endgame
int is_endgame(Board* board) {
    int empty_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board->board[i][j] == 0) {
                empty_count++;
            }
        }
    }
    return empty_count <= 12;  // Endgame with 12 or fewer empty squares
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

// Main negamax search algorithm with advanced optimizations
int negamax(Board* board, int depth, int alpha, int beta, char player, unsigned long long hash, SearchState* state) {
    // Check time limit
    if (time(NULL) - state->start_time >= state->time_limit) {
        return 0;  // Time out
    }
    
    state->nodes_searched++;
    
    // Check transposition table
    int tt_index = hash % HASH_SIZE;
    TTEntry* entry = &globals.transposition_table[tt_index];
    if (entry->hash == hash && entry->depth >= depth) {
        return entry->score;
    }
    
    // Terminal node evaluation
    if (depth <= 0) {
        int score = quiescence_search(board, QUIESCENCE_DEPTH, alpha, beta, player, state);
        return score;
    }
    
    // Get valid moves
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    if (move_count == 0) {
        // No valid moves - pass turn
        char opponent = (player == 1) ? 2 : 1;
        Move opponent_moves[MAX_MOVES];
        int opponent_count = get_valid_moves(board->board, opponent, opponent_moves);
        
        if (opponent_count == 0) {
            // Game over - evaluate final position
            return evaluate_position(board, player, get_phase(board));
        }
        
        // Pass turn and continue search
        return -negamax(board, depth - 1, -beta, -alpha, opponent, hash, state);
    }
    
    // Order moves for better pruning
    order_moves(moves, move_count, board, depth);
    
    int best_score = -9999;
    char flag = 'L';  // Lower bound
    
    for (int i = 0; i < move_count; i++) {
        // Make move on copy
        Board new_board = *board;
        make_move(new_board.board, moves[i].row, moves[i].col, player);
        
        // Calculate new hash
        unsigned long long new_hash = hash ^ globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        
        // Recursive search
        char opponent = (player == 1) ? 2 : 1;
        int score = -negamax(&new_board, depth - 1, -beta, -alpha, opponent, new_hash, state);
        
        if (score > best_score) {
            best_score = score;
            if (score > alpha) {
                alpha = score;
                flag = 'E';  // Exact score
                
                // Update history and killer moves
                update_history_score(moves[i].row, moves[i].col, depth);
                if (score >= beta) {
                    update_killer_move(moves[i].row, moves[i].col, depth);
                    flag = 'U';  // Upper bound
                    break;  // Beta cutoff
                }
            }
        }
    }
    
    // Store in transposition table
    entry->hash = hash;
    entry->depth = depth;
    entry->score = best_score;
    entry->flag = flag;
    entry->timestamp = state->start_time;
    
    return best_score;
}

// Parallel search implementation
void* parallel_search_thread(void* arg) {
    ThreadData* data = (ThreadData*)arg;
    data->result = negamax(&data->board, data->depth, data->alpha, data->beta, 
                          data->player, data->hash, data->state);
    return NULL;
}

// Enhanced get_best_move with parallel search
Move get_best_move(Board* board, char player, int max_depth) {
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board->board, player, moves);
    
    if (move_count == 0) {
        Move no_move = {-1, -1};
        return no_move;
    }
    
    // Initialize search state
    SearchState state;
    state.depth = max_depth;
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
    
    // Start parallel search for top moves
    for (int i = 0; i < move_count && i < MAX_THREADS; i++) {
        thread_data[i].board = *board;
        make_move(thread_data[i].board.board, moves[i].row, moves[i].col, player);
        thread_data[i].depth = max_depth - 1;
        thread_data[i].alpha = -9999;
        thread_data[i].beta = 9999;
        thread_data[i].player = (player == 1) ? 2 : 1;
        thread_data[i].hash = board->hash ^ globals.zobrist_table[moves[i].row][moves[i].col][player-1];
        thread_data[i].state = &state;
        
        pthread_create(&threads[i], NULL, parallel_search_thread, &thread_data[i]);
        active_threads++;
    }
    
    // Wait for all threads to complete
    for (int i = 0; i < active_threads; i++) {
        pthread_join(threads[i], NULL);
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
    
    // Initialize Zobrist hashing
    init_zobrist();
    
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
    return PyModule_Create(&othello_ai_module);
}

// Module cleanup
static void cleanup_module(void) {
    cleanup_globals();
} 