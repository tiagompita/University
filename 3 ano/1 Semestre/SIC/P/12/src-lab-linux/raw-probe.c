#include <stdio.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
int main(void) {
    printf("real UID=%ld; effective UID=%ld\n",
           (long)getuid(), (long)geteuid());
    int fd = socket(AF_INET, SOCK_RAW, IPPROTO_ICMP);
    if (fd < 0) { perror("socket"); return 1; }
    puts("Raw socket created; no traffic sent.");
    close(fd);
    return 0;
}
