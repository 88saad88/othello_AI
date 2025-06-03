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
        // Strategic weights for different game phases
        this.weights = {
            corner: 80,    // Reduced from 100
            edge: 15,      // Reduced from 20
            mobility: 8,   // Reduced from 10
            stability: 10, // Reduced from 15
            parity: 3      // Reduced from 5
        };
        // Add known openings
        this.openings = {
            'initial': [{row: 2, col: 3}, {row: 3, col: 2}, {row: 5, col: 4}, {row: 4, col: 5}],
            'corner_attack': [
                {row: 0, col: 2}, {row: 2, col: 0}, {row: 5, col: 0}, {row: 7, col: 2},
                {row: 0, col: 5}, {row: 2, col: 7}, {row: 5, col: 7}, {row: 7, col: 5}
            ],
            'edge_control': [
                {row: 0, col: 3}, {row: 0, col: 4}, {row: 3, col: 0}, {row: 4, col: 0},
                {row: 3, col: 7}, {row: 4, col: 7}, {row: 7, col: 3}, {row: 7, col: 4}
            ]
        };
    }

    isOpening(board) {
        const pieceCount = board.flat().filter(x => x !== null).length;
        return pieceCount <= 10;
    }

    getOpeningMove(board, color) {
        const moves = this.getValidMovesForBoard(board, color);
        if (!moves.length) return null;

        // Prioritize corners
        for (const move of moves) {
            if (this.isCorner(move)) return move;
        }

        // Then corner attacks
        for (const move of moves) {
            if (this.openings.corner_attack.some(opening => 
                opening.row === move.row && opening.col === move.col)) {
                return move;
            }
        }

        // Then edge control
        for (const move of moves) {
            if (this.openings.edge_control.some(opening => 
                opening.row === move.row && opening.col === move.col)) {
                return move;
            }
        }

        // Finally standard openings
        for (const move of moves) {
            if (this.openings.initial.some(opening => 
                opening.row === move.row && opening.col === move.col)) {
                return move;
            }
        }

        return moves[0];
    }

    isCorner(move) {
        return (move.row === 0 || move.row === 7) && (move.col === 0 || move.col === 7);
    }

    isEdge(move) {
        return move.row === 0 || move.row === 7 || move.col === 0 || move.col === 7;
    }

    getMove() {
        const tt = new TranspositionTable();
        const zobrist = new Zobrist();

        // Check if we're in opening phase
        if (this.isOpening(this.game.board)) {
            const move = this.getOpeningMove(this.game.board, this.game.currentPlayer);
            if (move) return move;
        }

        const moves = Array.from(this.game.validMoves).map(move => {
            const [row, col] = move.split(',').map(Number);
            return { row, col };
        });

        if (moves.length === 0) return null;

        // Adaptive depth based on game state
        const pieceCount = this.game.board.flat().filter(x => x !== null).length;
        const mobility = moves.length;
        let maxDepth = 4; // Reduced from 6
        
        // Increase depth in endgame or when few moves available
        if (pieceCount > 50) maxDepth = 6; // Reduced from 8
        else if (mobility <= 5) maxDepth = 5; // Reduced from 7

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

    sortMoves(moves, board, player) {
        return moves.map(move => {
            const score = this.quickEvaluateMove(move, board, player);
            return { ...move, score };
        }).sort((a, b) => b.score - a.score);
    }

    quickEvaluateMove(move, board, player) {
        let score = 0;
        const { row, col } = move;
        
        // Corner bonus (100 points)
        if (this.isCorner(move)) {
            score += 100;
        }
        // Edge bonus (20 points)
        else if (this.isEdge(move)) {
            score += 20;
        }
        
        // Mobility bonus (number of flips)
        const piecesToFlip = this.getPiecesToFlipForBoard(board, row, col, player);
        score += piecesToFlip.length;
        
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

        // Add strategic evaluations
        score += this.evaluateCorners(board, player) * this.weights.corner;
        score += this.evaluateEdges(board, player) * this.weights.edge;
        score += this.evaluateMobility(board, player) * this.weights.mobility;
        score += this.evaluateStability(board, player) * this.weights.stability;
        score += this.evaluateParity(board, player) * this.weights.parity;

        return score;
    }

    evaluateCorners(board, player) {
        const corners = [[0,0], [0,7], [7,0], [7,7]];
        let score = 0;
        
        for (const [r, c] of corners) {
            if (board[r][c] === player) {
                score += 1;
                // Bonus for controlling adjacent edges
                score += this.evaluateCornerAdjacentEdges(board, r, c, player) * 0.5;
            }
            else if (board[r][c] === this.getOpponent(player)) {
                score -= 1;
            }
        }
        
        return score;
    }

    evaluateCornerAdjacentEdges(board, cornerRow, cornerCol, player) {
        let score = 0;
        const opponent = this.getOpponent(player);
        
        // Check horizontal edge
        for (let c = 1; c < 7; c++) {
            if (cornerRow === 0) {
                if (board[0][c] === player) score += 1;
                else if (board[0][c] === opponent) score -= 1;
            } else {
                if (board[7][c] === player) score += 1;
                else if (board[7][c] === opponent) score -= 1;
            }
        }
        
        // Check vertical edge
        for (let r = 1; r < 7; r++) {
            if (cornerCol === 0) {
                if (board[r][0] === player) score += 1;
                else if (board[r][0] === opponent) score -= 1;
            } else {
                if (board[r][7] === player) score += 1;
                else if (board[r][7] === opponent) score -= 1;
            }
        }
        
        return score;
    }

    evaluateEdges(board, player) {
        let score = 0;
        const opponent = this.getOpponent(player);
        
        // Evaluate all edges except corners
        for (let i = 1; i < 7; i++) {
            // Top edge
            if (board[0][i] === player) score += 1;
            else if (board[0][i] === opponent) score -= 1;
            
            // Bottom edge
            if (board[7][i] === player) score += 1;
            else if (board[7][i] === opponent) score -= 1;
            
            // Left edge
            if (board[i][0] === player) score += 1;
            else if (board[i][0] === opponent) score -= 1;
            
            // Right edge
            if (board[i][7] === player) score += 1;
            else if (board[i][7] === opponent) score -= 1;
        }
        
        return score;
    }

    evaluateMobility(board, player) {
        const myMoves = this.getValidMovesForBoard(board, player).length;
        const oppMoves = this.getValidMovesForBoard(board, this.getOpponent(player)).length;
        
        // Bonus for having more moves than opponent
        let score = myMoves - oppMoves;
        
        // Penalty for moves that give opponent corner access
        score -= this.countDangerousMoves(board, player) * 2;
        
        return score;
    }

    countDangerousMoves(board, player) {
        let dangerousCount = 0;
        const moves = this.getValidMovesForBoard(board, player);
        const corners = [[0,0], [0,7], [7,0], [7,7]];
        
        for (const move of moves) {
            for (const [cornerRow, cornerCol] of corners) {
                if (this.isDangerousMove(board, move, cornerRow, cornerCol)) {
                    dangerousCount++;
                    break;
                }
            }
        }
        
        return dangerousCount;
    }

    isDangerousMove(board, move, cornerRow, cornerCol) {
        // Check if move is adjacent to corner
        const rowDiff = Math.abs(move.row - cornerRow);
        const colDiff = Math.abs(move.col - cornerCol);
        
        if (rowDiff <= 1 && colDiff <= 1) {
            // Check if corner is empty
            if (board[cornerRow][cornerCol] === null) {
                return true;
            }
        }
        
        return false;
    }

    evaluateStability(board, player) {
        let stability = 0;
        const opponent = this.getOpponent(player);
        
        // Check for stable discs (can't be flipped)
        for (let r = 0; r < 8; r++) {
            for (let c = 0; c < 8; c++) {
                if (board[r][c] === player) {
                    if (this.isStableDisc(board, r, c, player)) {
                        stability += 1;
                    }
                } else if (board[r][c] === opponent) {
                    if (this.isStableDisc(board, r, c, opponent)) {
                        stability -= 1;
                    }
                }
            }
        }
        
        return stability;
    }

    isStableDisc(board, row, col, player) {
        // A disc is stable if it's connected to a corner or edge
        // and all adjacent discs in that direction are of the same color
        const directions = [
            [-1, -1], [-1, 0], [-1, 1],
            [0, -1],           [0, 1],
            [1, -1],  [1, 0],  [1, 1]
        ];
        
        for (const [dx, dy] of directions) {
            let x = row + dx;
            let y = col + dy;
            let isStableInDirection = true;
            
            while (x >= 0 && x < 8 && y >= 0 && y < 8) {
                if (board[x][y] !== player) {
                    isStableInDirection = false;
                    break;
                }
                x += dx;
                y += dy;
            }
            
            if (isStableInDirection) return true;
        }
        
        return false;
    }

    evaluateParity(board, player) {
        const totalDiscs = board.flat().filter(x => x !== null).length;
        const myDiscs = board.flat().filter(x => x === player).length;
        const oppDiscs = board.flat().filter(x => x === this.getOpponent(player)).length;
        
        // In endgame, having more discs is better
        if (totalDiscs > 50) {
            return myDiscs - oppDiscs;
        }
        
        // In early/mid game, having fewer discs can be advantageous
        // as it often means better mobility
        return oppDiscs - myDiscs;
    }

    getOpponent(player) {
        return player === 'black' ? 'white' : 'black';
    }

    getDynamicWeights(board) {
        // Opening game weights (simplified)
        const opening = [
            [80, -15, 8, 4, 4, 8, -15, 80],
            [-15, -40, -2, -2, -2, -2, -40, -15],
            [8, -2, 1, 1, 1, 1, -2, 8],
            [4, -2, 1, 1, 1, 1, -2, 4],
            [4, -2, 1, 1, 1, 1, -2, 4],
            [8, -2, 1, 1, 1, 1, -2, 8],
            [-15, -40, -2, -2, -2, -2, -40, -15],
            [80, -15, 8, 4, 4, 8, -15, 80]
        ];

        // Endgame weights (simplified)
        const endgame = [
            [100, -20, 10, 5, 5, 10, -20, 100],
            [-20, -50, -3, -3, -3, -3, -50, -20],
            [10, -3, 2, 2, 2, 2, -3, 10],
            [5, -3, 2, 2, 2, 2, -3, 5],
            [5, -3, 2, 2, 2, 2, -3, 5],
            [10, -3, 2, 2, 2, 2, -3, 10],
            [-20, -50, -3, -3, -3, -3, -50, -20],
            [100, -20, 10, 5, 5, 10, -20, 100]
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