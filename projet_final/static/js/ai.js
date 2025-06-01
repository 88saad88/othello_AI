// Enhanced AI implementation for Othello game

class Zobrist {
    constructor() {
        this.table = Array.from({ length: 8 }, () =>
            Array.from({ length: 8 }, () =>
                [this.rand32(), this.rand32()]
            )
        );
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
}

class TranspositionTable {
    constructor() {
        this.table = new Map();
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
        else if (pieceCount < 20) maxDepth = 5; // Reduce depth in opening

        let bestMove = null;
        let bestScore = -Infinity;

        for (const move of moves) {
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

        let value = -Infinity;
        for (const move of validMoves) {
            const newBoard = this.makeMoveOnBoardCloned(board, move.row, move.col, player);
            const newHash = zobrist.hashBoard(newBoard);
            const score = -this.minimaxWithTT(newBoard, depth - 1, -beta, -alpha, this.getOpponent(player), tt, zobrist, newHash);

            value = Math.max(value, score);
            alpha = Math.max(alpha, score);
            if (alpha >= beta) break; // Alpha-beta pruning
        }

        // Store in transposition table
        let flag = 'EXACT';
        if (value <= alpha) flag = 'UPPERBOUND';
        else if (value >= beta) flag = 'LOWERBOUND';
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