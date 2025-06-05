#include <Python.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>

#define BOARD_SIZE 8
#define MAX_DEPTH 64  // Maximum possible depth (all squares)
#define MAX_MOVES 64
#define HASH_SIZE 1000000
#define MAX_PATTERNS 100
#define MAX_PATTERN_SIZE 10
#define MAX_ENDGAME_DB 100000  // Increased endgame database size

// Board representation
typedef char Board[BOARD_SIZE][BOARD_SIZE];

// Move structure
typedef struct {
    int row;
    int col;
} Move;

// Pattern structure
typedef struct {
    int positions[MAX_PATTERN_SIZE][2];
    int size;
    int score;
} Pattern;

// Transposition table entry
typedef struct {
    unsigned long long hash;
    int depth;
    int score;
    char flag;
} TTEntry;

// Global variables
static TTEntry transposition_table[HASH_SIZE];
static int killer_moves[MAX_DEPTH][2];
static int history_table[BOARD_SIZE][BOARD_SIZE];
static int nodes_searched = 0;
static int defensive_mode = 0;
static float defensive_threshold = 0.6;

// Pattern definitions
static Pattern patterns[] = {
    // Corner traps
    {{{0,0}, {0,1}, {1,0}}, 3, -50},
    {{{0,7}, {0,6}, {1,7}}, 3, -50},
    {{{7,0}, {7,1}, {6,0}}, 3, -50},
    {{{7,7}, {7,6}, {6,7}}, 3, -50},
    
    // Edge traps
    {{{0,2}, {0,3}, {0,4}, {0,5}}, 4, -30},
    {{{7,2}, {7,3}, {7,4}, {7,5}}, 4, -30},
    {{{2,0}, {3,0}, {4,0}, {5,0}}, 4, -30},
    {{{2,7}, {3,7}, {4,7}, {5,7}}, 4, -30},
    
    // Diagonal traps
    {{{1,1}, {2,2}, {3,3}, {4,4}, {5,5}, {6,6}}, 6, -20},
    {{{1,6}, {2,5}, {3,4}, {4,3}, {5,2}, {6,1}}, 6, -20},
    
    // Wedges
    {{{0,1}, {1,0}, {1,1}}, 3, -40},
    {{{0,6}, {1,6}, {1,7}}, 3, -40},
    {{{6,0}, {6,1}, {7,1}}, 3, -40},
    {{{6,6}, {6,7}, {7,6}}, 3, -40},
    
    // Bridges
    {{{0,3}, {0,4}}, 2, -25},
    {{{7,3}, {7,4}}, 2, -25},
    {{{3,0}, {4,0}}, 2, -25},
    {{{3,7}, {4,7}}, 2, -25},
    
    // Walls
    {{{0,2}, {0,3}, {0,4}, {0,5}}, 4, -35},
    {{{7,2}, {7,3}, {7,4}, {7,5}}, 4, -35},
    {{{2,0}, {3,0}, {4,0}, {5,0}}, 4, -35},
    {{{2,7}, {3,7}, {4,7}, {5,7}}, 4, -35},
    
    // Advanced traps
    {{{1,1}, {1,2}, {2,1}, {2,2}}, 4, -45},
    {{{1,5}, {1,6}, {2,5}, {2,6}}, 4, -45},
    {{{5,1}, {5,2}, {6,1}, {6,2}}, 4, -45},
    {{{5,5}, {5,6}, {6,5}, {6,6}}, 4, -45},
    
    // Winning patterns
    {{{0,0}, {0,1}, {1,0}, {1,1}}, 4, 100},
    {{{0,6}, {0,7}, {1,6}, {1,7}}, 4, 100},
    {{{6,0}, {6,1}, {7,0}, {7,1}}, 4, 100},
    {{{6,6}, {6,7}, {7,6}, {7,7}}, 4, 100}
};

// Position weights for evaluation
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

// Defensive weights
static const int defensive_weights[BOARD_SIZE][BOARD_SIZE] = {
    {150, -30, 30, 10, 10, 30, -30, 150},
    {-30, -50, -10, -10, -10, -10, -50, -30},
    {30, -10, 20, 5, 5, 20, -10, 30},
    {10, -10, 5, 5, 5, 5, -10, 10},
    {10, -10, 5, 5, 5, 5, -10, 10},
    {30, -10, 20, 5, 5, 20, -10, 30},
    {-30, -50, -10, -10, -10, -10, -50, -30},
    {150, -30, 30, 10, 10, 30, -30, 150}
};

// Zobrist hashing
static unsigned long long zobrist_table[BOARD_SIZE][BOARD_SIZE][2];

// Endgame database
typedef struct {
    unsigned long long hash;
    Move best_move;
    int score;
} EndgameEntry;

static EndgameEntry endgame_db[MAX_ENDGAME_DB];
static int endgame_db_size = 0;

void init_zobrist() {
    srand(time(NULL));
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            for (int k = 0; k < 2; k++) {
                zobrist_table[i][j][k] = ((unsigned long long)rand() << 32) | rand();
            }
        }
    }
}

unsigned long long hash_board(Board board) {
    unsigned long long hash = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board[i][j] != 0) {
                hash ^= zobrist_table[i][j][board[i][j] - 1];
            }
        }
    }
    return hash;
}

// Helper functions
int is_valid_position(int row, int col) {
    return row >= 0 && row < BOARD_SIZE && col >= 0 && col < BOARD_SIZE;
}

int get_valid_moves(Board board, char player, Move* moves) {
    int move_count = 0;
    char opponent = (player == 1) ? 2 : 1;
    
    for (int row = 0; row < BOARD_SIZE; row++) {
        for (int col = 0; col < BOARD_SIZE; col++) {
            if (board[row][col] != 0) continue;
            
            int valid = 0;
            for (int dr = -1; dr <= 1; dr++) {
                for (int dc = -1; dc <= 1; dc++) {
                    if (dr == 0 && dc == 0) continue;
                    
                    int r = row + dr;
                    int c = col + dc;
                    int found_opponent = 0;
                    
                    while (is_valid_position(r, c)) {
                        if (board[r][c] == 0) break;
                        if (board[r][c] == player) {
                            if (found_opponent) {
                                valid = 1;
                                moves[move_count].row = row;
                                moves[move_count].col = col;
                                move_count++;
                            }
                            break;
                        }
                        found_opponent = 1;
                        r += dr;
                        c += dc;
                    }
                }
            }
        }
    }
    return move_count;
}

void make_move(Board board, int row, int col, char player) {
    char opponent = (player == 1) ? 2 : 1;
    board[row][col] = player;
    
    for (int dr = -1; dr <= 1; dr++) {
        for (int dc = -1; dc <= 1; dc++) {
            if (dr == 0 && dc == 0) continue;
            
            int r = row + dr;
            int c = col + dc;
            int found_opponent = 0;
            int flip_count = 0;
            int temp_r = r;
            int temp_c = c;
            
            while (is_valid_position(r, c)) {
                if (board[r][c] == 0) break;
                if (board[r][c] == player) {
                    if (found_opponent) {
                        // Flip pieces
                        for (int i = 0; i < flip_count; i++) {
                            board[temp_r + i*dr][temp_c + i*dc] = player;
                        }
                    }
                    break;
                }
                found_opponent = 1;
                flip_count++;
                r += dr;
                c += dc;
            }
        }
    }
}

int recognize_patterns(Board board, char player) {
    int score = 0;
    char opponent = (player == 1) ? 2 : 1;
    
    for (int p = 0; p < sizeof(patterns)/sizeof(Pattern); p++) {
        Pattern pattern = patterns[p];
        int match = 1;
        
        for (int i = 0; i < pattern.size; i++) {
            int row = pattern.positions[i][0];
            int col = pattern.positions[i][1];
            
            if (board[row][col] != opponent) {
                match = 0;
                break;
            }
        }
        
        if (match) {
            score += pattern.score;
        }
    }
    
    return score;
}

int evaluate_board(Board board, char player) {
    int score = 0;
    char opponent = (player == 1) ? 2 : 1;
    
    // Position evaluation
    const int* weights = defensive_mode ? (int*)defensive_weights : (int*)position_weights;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board[i][j] == player) {
                score += weights[i * BOARD_SIZE + j];
            } else if (board[i][j] == opponent) {
                score -= weights[i * BOARD_SIZE + j];
            }
        }
    }
    
    // Mobility evaluation
    Move moves[MAX_MOVES];
    int player_moves = get_valid_moves(board, player, moves);
    int opponent_moves = get_valid_moves(board, opponent, moves);
    score += (player_moves - opponent_moves) * (defensive_mode ? 5 : 10);
    
    // Corner control
    int corners[4][2] = {{0,0}, {0,7}, {7,0}, {7,7}};
    for (int i = 0; i < 4; i++) {
        if (board[corners[i][0]][corners[i][1]] == player) {
            score += defensive_mode ? 150 : 100;
        } else if (board[corners[i][0]][corners[i][1]] == opponent) {
            score -= defensive_mode ? 150 : 100;
        }
    }
    
    // Pattern recognition
    score += recognize_patterns(board, player);
    
    return score;
}

// Add iterative deepening with time management
typedef struct {
    int depth;
    int score;
    Move best_move;
    time_t start_time;
    int time_limit;  // in seconds
} SearchState;

int negamax(Board board, int depth, int alpha, int beta, char player, unsigned long long hash, SearchState* state) {
    // Check time limit
    if (time(NULL) - state->start_time >= state->time_limit) {
        return 0;  // Time out
    }
    
    nodes_searched++;
    
    // Check transposition table
    int tt_index = hash % HASH_SIZE;
    if (transposition_table[tt_index].hash == hash && 
        transposition_table[tt_index].depth >= depth) {
        return transposition_table[tt_index].score;
    }
    
    if (depth == 0) {
        return evaluate_board(board, player);
    }
    
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board, player, moves);
    
    if (move_count == 0) {
        // Pass move
        char opponent = (player == 1) ? 2 : 1;
        int opponent_moves = get_valid_moves(board, opponent, moves);
        if (opponent_moves == 0) {
            // Game over
            return evaluate_board(board, player);
        }
        return -negamax(board, depth - 1, -beta, -alpha, opponent, hash, state);
    }
    
    int best_score = -9999;
    char flag = 'L';
    
    for (int i = 0; i < move_count; i++) {
        Board new_board;
        memcpy(new_board, board, sizeof(Board));
        make_move(new_board, moves[i].row, moves[i].col, player);
        
        unsigned long long new_hash = hash ^ zobrist_table[moves[i].row][moves[i].col][player-1];
        int score = -negamax(new_board, depth - 1, -beta, -alpha, (player == 1) ? 2 : 1, new_hash, state);
        
        if (score > best_score) {
            best_score = score;
            if (score > alpha) {
                alpha = score;
                flag = 'E';
                if (depth == state->depth) {
                    state->best_move = moves[i];
                    state->score = score;
                }
            }
        }
        
        if (alpha >= beta) {
            flag = 'U';
            break;
        }
    }
    
    // Store in transposition table
    transposition_table[tt_index].hash = hash;
    transposition_table[tt_index].depth = depth;
    transposition_table[tt_index].score = best_score;
    transposition_table[tt_index].flag = flag;
    
    return best_score;
}

Move get_best_move(Board board, char player, int max_depth) {
    Move moves[MAX_MOVES];
    int move_count = get_valid_moves(board, player, moves);
    
    if (move_count == 0) {
        Move no_move = {-1, -1};
        return no_move;
    }
    
    // Check endgame database
    unsigned long long hash = hash_board(board);
    for (int i = 0; i < endgame_db_size; i++) {
        if (endgame_db[i].hash == hash) {
            return endgame_db[i].best_move;
        }
    }
    
    // Calculate piece count for defensive mode
    int piece_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board[i][j] != 0) piece_count++;
        }
    }
    
    // Enable defensive mode if behind
    int player_count = 0;
    for (int i = 0; i < BOARD_SIZE; i++) {
        for (int j = 0; j < BOARD_SIZE; j++) {
            if (board[i][j] == player) player_count++;
        }
    }
    
    defensive_mode = (float)player_count / piece_count < defensive_threshold;
    
    // Initialize search state
    SearchState state;
    state.depth = max_depth;
    state.start_time = time(NULL);
    state.time_limit = 5;  // 5 seconds per move
    
    // Iterative deepening
    int current_depth = 1;
    Move best_move = moves[0];
    int best_score = -9999;
    
    while (current_depth <= max_depth && time(NULL) - state.start_time < state.time_limit) {
        state.depth = current_depth;
        int score = negamax(board, current_depth, -9999, 9999, player, hash, &state);
        
        if (time(NULL) - state.start_time >= state.time_limit) {
            break;  // Time out
        }
        
        best_move = state.best_move;
        best_score = state.score;
        current_depth++;
    }
    
    // Store in endgame database if appropriate
    int empty_count = 64 - piece_count;
    if (empty_count <= 10 && endgame_db_size < MAX_ENDGAME_DB) {
        endgame_db[endgame_db_size].hash = hash;
        endgame_db[endgame_db_size].best_move = best_move;
        endgame_db[endgame_db_size].score = best_score;
        endgame_db_size++;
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
                board[i][j] = 0;
            } else {
                const char* value = PyUnicode_AsUTF8(cell);
                board[i][j] = (value[0] == 'B') ? 1 : 2;
            }
        }
    }
    
    // Initialize Zobrist hashing
    init_zobrist();
    
    // Get best move
    Move best_move = get_best_move(board, player, max_depth);
    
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
    return PyModule_Create(&othello_ai_module);
} 