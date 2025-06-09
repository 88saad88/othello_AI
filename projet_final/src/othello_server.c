#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <errno.h>

#define PORT 4321
#define MAX_CLIENTS 2
#define BUF_SIZE 1024

// --- Placeholders for your AI and board logic ---
typedef struct {
    char board[8][8];
    char current_player; // 'B' or 'W'
} GameState;

void init_game(GameState* game) {
    memset(game->board, 0, sizeof(game->board));
    game->board[3][3] = 'W';
    game->board[3][4] = 'B';
    game->board[4][3] = 'B';
    game->board[4][4] = 'W';
    game->current_player = 'B';
}

int is_game_over(GameState* game) {
    // TODO: Implement your own logic
    return 0;
}

char* get_winner(GameState* game) {
    // TODO: Implement your own logic
    return "NONE";
}

int is_valid_move(GameState* game, const char* move, char player) {
    // TODO: Implement your own logic
    return 1;
}

void apply_move(GameState* game, const char* move, char player) {
    // TODO: Implement your own logic
    game->current_player = (player == 'B') ? 'W' : 'B';
}

void get_ai_move(GameState* game, char player, char* move_out) {
    // TODO: Call your C AI here and write move to move_out (e.g., "C4")
    strcpy(move_out, "C4"); // Dummy move
}
// --- End placeholders ---

void send_message(int sock, const char* msg) {
    send(sock, msg, strlen(msg), 0);
    send(sock, "\n", 1, 0);
}

int main() {
    int server_fd, client_socks[MAX_CLIENTS], client_count = 0;
    struct sockaddr_in address;
    socklen_t addrlen = sizeof(address);
    char buffer[BUF_SIZE];

    GameState game;
    init_game(&game);

    // 1. Setup TCP server
    server_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (server_fd == 0) { perror("socket failed"); exit(EXIT_FAILURE); }
    int opt = 1;
    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(PORT);

    if (bind(server_fd, (struct sockaddr*)&address, sizeof(address)) < 0) {
        perror("bind failed"); exit(EXIT_FAILURE);
    }
    if (listen(server_fd, 2) < 0) {
        perror("listen failed"); exit(EXIT_FAILURE);
    }
    printf("Othello server listening on port %d...\n", PORT);

    // 2. Accept two clients
    while (client_count < MAX_CLIENTS) {
        int new_sock = accept(server_fd, (struct sockaddr*)&address, &addrlen);
        if (new_sock < 0) { perror("accept failed"); exit(EXIT_FAILURE); }
        client_socks[client_count] = new_sock;
        char role_msg[16];
        snprintf(role_msg, sizeof(role_msg), "-1|P%d", client_count + 1);
        send_message(new_sock, role_msg);
        printf("Client %d connected, sent: %s\n", client_count + 1, role_msg);
        client_count++;
    }

    // 3. Game loop
    int current = 0; // 0: P1/Black, 1: P2/White
    char move[8];
    while (1) {
        int sock = client_socks[current];
        int n = recv(sock, buffer, BUF_SIZE - 1, 0);
        if (n <= 0) { printf("Client %d disconnected\n", current + 1); break; }
        buffer[n] = '\0';
        char* msg = strtok(buffer, "\n");
        while (msg) {
            printf("Received: %s\n", msg);
            // Parse protocol
            if (strncmp(msg, "1|", 2) == 0) {
                // Move message: 1|MOVE|PLAYER
                char* token = strtok(msg, "|");
                char* move_str = strtok(NULL, "|");
                char* player_str = strtok(NULL, "|");
                if (!move_str || !player_str) {
                    send_message(sock, "-5"); // Message misunderstood
                } else if (!is_valid_move(&game, move_str, player_str[0])) {
                    send_message(sock, "-3"); // Illegal move
                } else {
                    apply_move(&game, move_str, player_str[0]);
                    // Broadcast move to both clients
                    char move_msg[32];
                    snprintf(move_msg, sizeof(move_msg), "1|%s|%s", move_str, player_str);
                    send_message(client_socks[0], move_msg);
                    send_message(client_socks[1], move_msg);
                    // Check for game over
                    if (is_game_over(&game)) {
                        char* winner = get_winner(&game);
                        char end_msg[16];
                        snprintf(end_msg, sizeof(end_msg), "2|%s", winner);
                        send_message(client_socks[0], end_msg);
                        send_message(client_socks[1], end_msg);
                        goto cleanup;
                    }
                    // If next player is AI, auto-play
                    // (Optional: implement AI-vs-AI loop here)
                }
            }
            // ... handle other protocol codes as needed ...
            msg = strtok(NULL, "\n");
        }
        current = 1 - current; // Switch player
    }

cleanup:
    for (int i = 0; i < MAX_CLIENTS; i++) close(client_socks[i]);
    close(server_fd);
    printf("Server shut down.\n");
    return 0;
} 