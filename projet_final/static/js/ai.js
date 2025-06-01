// Enhanced AI implementation for Othello game

class Zobrist {
    constructor() {
        // Pre-compute random numbers for better performance
        this.table = Array.from({ length: 8 }, () =>
            Array.from({ length: 8 }, () =>
                [this.rand32(), this.rand32()]
            )
        );
        // Cache for hash updates
        this.hashCache = new Map();
    }

    rand32() {
        return Math.floor(Math.random() * 0xFFFFFFFF);
    }

    hashBoard(board) {
        let hash = 0;
        for (let r = 0; r < 8; r++) {
            for (let c = 0; c < 8; c++) {
                if (board[r][c] === 'black') hash ^= this.table[r][c][0];
                else if (board[r][c] === 'white') hash ^= this.table[r][c][1];
            }
        }
        return hash >>> 0;
    }

    // Fast hash update for a single move
    updateHash(hash, row, col, oldValue, newValue) {
        const key = `${hash},${row},${col},${oldValue},${newValue}`;
        if (this.hashCache.has(key)) {
            return this.hashCache.get(key);
        }
        
        let newHash = hash;
        if (oldValue === 'black') newHash ^= this.table[row][col][0];
        else if (oldValue === 'white') newHash ^= this.table[row][col][1];
        
        if (newValue === 'black') newHash ^= this.table[row][col][0];
        else if (newValue === 'white') newHash ^= this.table[row][col][1];
        
        this.hashCache.set(key, newHash >>> 0);
        return newHash >>> 0;
    }
}

class TranspositionTable {
    constructor() {
        this.table = new Map();
        this.maxSize = 1000000; // Limit table size to prevent memory issues
    }

    get(hash, depth, alpha, beta) {
        const entry = this.table.get(hash);
        if (!entry || entry.depth < depth) return null;

        if (entry.flag === 'EXACT') return entry.score;
        if (entry.flag === 'LOWERBOUND' && entry.score > alpha) alpha = entry.score;
        if (entry.flag === 'UPPERBOUND' && entry.score < beta) beta = entry.score;

        if (alpha >= beta) return entry.score;
        return null;
    }

    set(hash, score, depth, flag) {
        // Implement LRU-like behavior
        if (this.table.size >= this.maxSize) {
            const firstKey = this.table.keys().next().value;
            this.table.delete(firstKey);
        }
        this.table.set(hash, { score, depth, flag });
    }
}

class EnhancedAI {
    constructor(game) {
        this.game = game;
    }

    getMove() {
        const tt = new TranspositionTable();
        const zobrist = new Zobrist();

        const moves = Array.from(this.game.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { row, col };
        });

        if (moves.length === 0) return null;

        // Adaptive depth based on game state
        const pieceCount = this.game.board.flat().filter(x => x !== null).length;
        const mobility = moves.length;
        let maxDepth = 6;
        
        // Increase depth in endgame or when few moves available
        if (pieceCount > 50) maxDepth = 8;
        else if (mobility <= 5) maxDepth = 7;
        else if (pieceCount < 20) maxDepth = 5;

        // Sort moves by evaluation for better alpha-beta pruning
        const sortedMoves = this.sortMoves(moves, this.game.board, this.game.currentPlayer);
        
        let bestMove = null;
        let bestScore = -Infinity;

        for (const move of sortedMoves) {
            const newBoard = this.makeMoveOnBoardCloned(this.game.board, move.row, move.col, this.game.currentPlayer);
            const hash = zobrist.hashBoard(newBoard);
            const score = -this.minimaxWithTT(newBoard, maxDepth - 1, -Infinity, Infinity, 
                                             this.getOpponent(this.game.currentPlayer), tt, zobrist, hash);

            if (score > bestScore) {
                bestScore = score;
                bestMove = move;
            }
        }

        return bestMove;
    }

    getPiecesToFlipForBoard(board, row, col, player) {
        const piecesToFlip = [];
        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];
        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            const tempPieces = [];
            let foundOpponent = false;
            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (board[x][y] === null) break;
                if (board[x][y] === player) {
                    if (foundOpponent) {
                        piecesToFlip.push(...tempPieces);
                    }
                    break;
                }
                foundOpponent = true;
                tempPieces.push([x, y]);
                x += dx;
                y += dy;
            }
        }
        return piecesToFlip;
    }

    makeMoveOnBoardCloned(board, row, col, player) {
        const newBoard = board.map(r => [...r]);
        const piecesToFlip = this.getPiecesToFlipForBoard(board, row, col, player);
        newBoard[row][col] = player;
        for (const [r, c] of piecesToFlip) {
            newBoard[r][c] = player;
        }
        return newBoard;
    }

    // Add move ordering for better alpha-beta pruning
    sortMoves(moves, board, player) {
        return moves.map(move => {
            const score = this.quickEvaluateMove(move, board, player);
            return { ...move, score };
        }).sort((a, b) => b.score - a.score);
    }

    quickEvaluateMove(move, board, player) {
        let score = 0;
        const { row, col } = move;
        
        // Corner bonus
        if ((row === 0 || row === 7) && (col === 0 || col === 7)) {
            score += 100;
        }
        
        // Edge bonus
        else if (row === 0 || row === 7 || col === 0 || col === 7) {
            score += 10;
        }
        
        // Mobility bonus
        const piecesToFlip = this.getPiecesToFlipForBoard(board, row, col, player);
        score += piecesToFlip.length * 2;
        
        return score;
    }

    minimaxWithTT(board, depth, alpha, beta, player, tt, zobrist, hash) {
        if (depth === 0) return this.evaluateBoardAdvanced(board, player);

        const cached = tt.get(hash, depth, alpha, beta);
        if (cached !== null) return cached;

        const validMoves = this.getValidMovesForBoard(board, player);
        if (validMoves.length === 0) {
            const oppMoves = this.getValidMovesForBoard(board, this.getOpponent(player));
            if (oppMoves.length === 0) return this.evaluateBoardAdvanced(board, player);
            return -this.minimaxWithTT(board, depth - 1, -beta, -alpha, this.getOpponent(player), tt, zobrist, hash);
        }

        // Sort moves for better alpha-beta pruning
        const sortedMoves = this.sortMoves(validMoves, board, player);
        
        let value = -Infinity;
        let flag = 'UPPERBOUND';

        for (const move of sortedMoves) {
            const newBoard = this.makeMoveOnBoardCloned(board, move.row, move.col, player);
            const newHash = zobrist.updateHash(hash, move.row, move.col, null, player);
            const score = -this.minimaxWithTT(newBoard, depth - 1, -beta, -alpha, this.getOpponent(player), tt, zobrist, newHash);

            value = Math.max(value, score);
            if (value > alpha) {
                alpha = value;
                flag = 'EXACT';
            }
            if (alpha >= beta) {
                flag = 'LOWERBOUND';
                break;
            }
        }

        tt.set(hash, value, depth, flag);
        return value;
    }

    evaluateBoardAdvanced(board, player) {
        const weights = this.getDynamicWeights(board);
        let score = 0;

        // Position evaluation with dynamic weights
        for (let r = 0; r < 8; r++) {
            for (let c = 0; c < 8; c++) {
                const cell = board[r][c];
                if (cell === player) score += weights[r][c];
                else if (cell === this.getOpponent(player)) score -= weights[r][c];
            }
        }

        // Mobility evaluation
        const myMoves = this.getValidMovesForBoard(board, player).length;
        const oppMoves = this.getValidMovesForBoard(board, this.getOpponent(player)).length;
        score += (myMoves - oppMoves) * 10;

        // Corner bonus (corners are extremely valuable)
        const corners = [[0,0], [0,7], [7,0], [7,7]];
        for (const [r, c] of corners) {
            if (board[r][c] === player) score += 25;
            else if (board[r][c] === this.getOpponent(player)) score -= 25;
        }

        // Stability evaluation (pieces that can't be flipped)
        score += this.evaluateStability(board, player) * 5;

        return score;
    }

    evaluateStability(board, player) {
        let stability = 0;
        
        // Check corners (always stable if occupied)
        const corners = [[0,0], [0,7], [7,0], [7,7]];
        for (const [r, c] of corners) {
            if (board[r][c] === player) stability += 4;
            else if (board[r][c] === this.getOpponent(player)) stability -= 4;
        }
        
        // Check edges (more stable than center)
        for (let i = 0; i < 8; i++) {
            // Top and bottom edges
            if (board[0][i] === player) stability += 2;
            else if (board[0][i] === this.getOpponent(player)) stability -= 2;
            
            if (board[7][i] === player) stability += 2;
            else if (board[7][i] === this.getOpponent(player)) stability -= 2;
            
            // Left and right edges
            if (board[i][0] === player) stability += 2;
            else if (board[i][0] === this.getOpponent(player)) stability -= 2;
            
            if (board[i][7] === player) stability += 2;
            else if (board[i][7] === this.getOpponent(player)) stability -= 2;
        }
        
        return stability;
    }

    getOpponent(player) {
        return player === 'black' ? 'white' : 'black';
    }

    getDynamicWeights(board) {
        // Opening game weights (favor corners, avoid bad squares)
        const opening = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [5, -2, -1, -1, -1, -1, -2, 5],
            [10, -2, -1, -1, -1, -1, -2, 10],
            [-20, -50, -2, -2, -2, -2, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
        ];

        // Endgame weights (maximize piece count)
        const endgame = [
            [120, -30, 12, 6, 6, 12, -30, 120],
            [-30, -60, -4, -4, -4, -4, -60, -30],
            [12, -4, 2, 2, 2, 2, -4, 12],
            [6, -4, 2, 3, 3, 2, -4, 6],
            [6, -4, 2, 3, 3, 2, -4, 6],
            [12, -4, 2, 2, 2, 2, -4, 12],
            [-30, -60, -4, -4, -4, -4, -60, -30],
            [120, -30, 12, 6, 6, 12, -30, 120]
        ];

        // Interpolate between opening and endgame based on piece count
        const count = board.flat().filter(x => x !== null).length;
        const alpha = Math.max(0, Math.min(1, (count - 20) / (58 - 20)));
        
        const weights = [];
        for (let r = 0; r < 8; r++) {
            weights[r] = [];
            for (let c = 0; c < 8; c++) {
                weights[r][c] = opening[r][c] * (1 - alpha) + endgame[r][c] * alpha;
            }
        }
        return weights;
    }

    getValidMovesForBoard(board, player) {
        const moves = [];
        for (let r = 0; r < 8; r++) {
            for (let c = 0; c < 8; c++) {
                if (board[r][c] === null && this.getPiecesToFlipForBoard(board, r, c, player).length > 0) {
                    moves.push({ row: r, col: c });
                }
            }
        }
        return moves;
    }
} 