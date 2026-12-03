#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

#define DATADIR "data"
#define PORT 1234

int main(void) {
    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) { perror("socket"); return EXIT_FAILURE; }
    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(PORT);
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(sock, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("bind"); close(sock); return EXIT_FAILURE;
    }
    fprintf(stderr, "Listening on 127.0.0.1:%d; pid=%ld\n",
            PORT, (long)getpid());

    for (;;) {
        struct sockaddr_in client;
        socklen_t client_len = sizeof(client);
        char request[256], path[512], reply[512];
        ssize_t n = recvfrom(sock, request, sizeof(request), MSG_TRUNC,
                             (struct sockaddr *)&client, &client_len);
        if (n < 0) {
            if (errno == EINTR) continue;
            perror("recvfrom"); break;
        }
        const char *response = "ERR invalid request\n";
        size_t response_len = strlen(response);
        if (n > 0 && (size_t)n < sizeof(request) &&
            !memchr(request, '\0', (size_t)n)) {
            request[n] = '\0';
            int m = snprintf(path, sizeof(path), "%s/%s", DATADIR, request);
            if (m > 0 && (size_t)m < sizeof(path)) {
                /* Deliberate teaching flaw: prefixing a path does not
                   enforce a filesystem boundary. */
                int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
                response = "ERR file unavailable\n";
                response_len = strlen(response);
                if (fd < 0) {
                    perror("open requested file");
                } else {
                    struct stat st;
                    if (fstat(fd, &st) == 0 && S_ISREG(st.st_mode)) {
                        ssize_t count = read(fd, reply, sizeof(reply));
                        if (count >= 0) {
                            response = reply;
                            response_len = (size_t)count;
                        } else perror("read");
                    }
                    close(fd);
                }
            }
        }
        if (sendto(sock, response, response_len, 0,
                   (struct sockaddr *)&client, client_len) < 0)
            perror("sendto");
    }
    close(sock);
    return EXIT_FAILURE;
}
