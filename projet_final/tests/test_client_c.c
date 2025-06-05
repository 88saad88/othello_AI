#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>

#define SERVER_IP "127.0.0.1"
#define SERVER_PORT 4321
#define BUF_SIZE 1024

void send_and_print(int sock, const char* msg) {
    char buf[BUF_SIZE];
    int len = strlen(msg);
    if (send(sock, msg, len, 0) != len) {
        perror("send");
        exit(1);
    }
    int n = recv(sock, buf, BUF_SIZE-1, 0);
    if (n < 0) {
        perror("recv");
        exit(1);
    }
    buf[n] = '\0';
    printf("Serveur: %s", buf);
}

int main(int argc, char* argv[]) {
    int sock;
    struct sockaddr_in serv_addr;
    char* server_ip = SERVER_IP;
    int server_port = SERVER_PORT;

    if (argc >= 2) {
        server_ip = argv[1];
    }
    if (argc >= 3) {
        server_port = atoi(argv[2]);
    }

    sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) {
        perror("socket");
        exit(1);
    }

    serv_addr.sin_family = AF_INET;
    serv_addr.sin_port = htons(server_port);
    if (inet_pton(AF_INET, server_ip, &serv_addr.sin_addr) <= 0) {
        perror("inet_pton");
        exit(1);
    }

    if (connect(sock, (struct sockaddr*)&serv_addr, sizeof(serv_addr)) < 0) {
        perror("connect");
        exit(1);
    }
    printf("Connecté à %s:%d\n", server_ip, server_port);

    // 1. Initialisation
    printf("Envoi: 0\\n");
    send_and_print(sock, "0\n");
    sleep(1);

    // 2. Jouer un coup (ex: D3 pour Noir)
    printf("Envoi: 1|D3|B\\n");
    send_and_print(sock, "1|D3|B\n");
    sleep(1);

    // 3. Fin de partie (Noir gagne)
    printf("Envoi: 2|B\\n");
    send_and_print(sock, "2|B\n");
    sleep(1);

    close(sock);
    printf("Déconnexion.\n");
    return 0;
} 