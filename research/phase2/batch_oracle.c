#include "internal.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

int main(int argc, char **argv) {
    uint32_t schedule[28][4];
    uint8_t material[448], buffer[65536];
    unsigned long rounds;
    char *end = NULL;
    int decrypt, free_keys, result = EXIT_FAILURE;
    size_t key_bytes, n;
#ifdef _WIN32
    if (_setmode(_fileno(stdin),_O_BINARY) == -1 || _setmode(_fileno(stdout),_O_BINARY) == -1) return 2;
#endif
    if (argc != 4) { fputs("usage: phase2_oracle master|free enc|dec 0..28\n",stderr); return 2; }
    free_keys = strcmp(argv[1],"free") == 0;
    if (!free_keys && strcmp(argv[1],"master") != 0) return 2;
    decrypt = strcmp(argv[2],"dec") == 0;
    if (!decrypt && strcmp(argv[2],"enc") != 0) return 2;
    if (argv[3][0] == '\0') return 2;
    for (const char *p = argv[3]; *p; ++p) if (*p < '0' || *p > '9') return 2;
    errno = 0; rounds = strtoul(argv[3],&end,10);
    if (errno || *end || rounds > 28) return 2;
    key_bytes = free_keys ? 448 : 32;
    if (fread(material,1,key_bytes,stdin) != key_bytes) goto done;
    if (free_keys) {
        for (size_t r = 0; r < 28; ++r)
            for (size_t j = 0; j < 4; ++j) schedule[r][j] = il_load32(material+16*r+4*j);
    } else if (il_expand_key(material,32,schedule) != 1) goto done;
    while ((n = fread(buffer,1,sizeof(buffer),stdin)) != 0) {
        if (n%16 != 0) goto done;
        for (size_t offset = 0; offset < n; offset += 16) {
            uint32_t state[4];
            for (size_t j = 0; j < 4; ++j) state[j] = il_load32(buffer+offset+4*j);
            if (decrypt) {
                for (size_t r = (size_t)rounds; r-- > 0;) il_test_reverse_round(state,schedule[r]);
            } else {
                for (size_t r = 0; r < (size_t)rounds; ++r) il_test_forward_round(state,schedule[r]);
            }
            for (size_t j = 0; j < 4; ++j) il_store32(buffer+offset+4*j,state[j]);
            il_cleanse(state,sizeof(state));
        }
        if (fwrite(buffer,1,n,stdout) != n) goto done;
    }
    if (!ferror(stdin) && !ferror(stdout) && fflush(stdout) == 0) result = EXIT_SUCCESS;
done:
    il_cleanse(material,sizeof(material)); il_cleanse(schedule,sizeof(schedule));
    il_cleanse(buffer,sizeof(buffer));
    if (result) fputs("invalid or failed batch request\n",stderr);
    return result;
}
