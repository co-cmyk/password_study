/* Max normalised Levenshtein similarity of each string to any other string in its group. */
#include <stdio.h>
#include <stdlib.h>
#define MAXL 1024
static int lev(const int *a, int la, const int *b, int lb, int *prev, int *cur) {
    for (int j = 0; j <= lb; j++) prev[j] = j;
    for (int i = 1; i <= la; i++) {
        cur[0] = i;
        for (int j = 1; j <= lb; j++) {
            int c = prev[j - 1] + (a[i - 1] != b[j - 1]);
            int d = prev[j] + 1, e = cur[j - 1] + 1;
            cur[j] = c < d ? (c < e ? c : e) : (d < e ? d : e);
        }
        int *t = prev; prev = cur; cur = t;
    }
    return prev[lb];
}
int main(void) {
    char tag[4]; long gid; int k;
    int *prev = malloc(sizeof(int) * (MAXL + 1)), *cur = malloc(sizeof(int) * (MAXL + 1));
    while (scanf("%3s %ld %d", tag, &gid, &k) == 3) {
        int **s = malloc(sizeof(int *) * k), *len = malloc(sizeof(int) * k);
        double *best = malloc(sizeof(double) * k);
        for (int i = 0; i < k; i++) {
            scanf("%d", &len[i]); s[i] = malloc(sizeof(int) * (len[i] + 1));
            for (int j = 0; j < len[i]; j++) scanf("%d", &s[i][j]);
            best[i] = -1.0;
        }
        for (int i = 0; i < k; i++)
            for (int j = i + 1; j < k; j++) {
                int m = len[i] > len[j] ? len[i] : len[j];
                double sim = 1.0 - (double)lev(s[i], len[i], s[j], len[j], prev, cur) / m;
                if (sim > best[i]) best[i] = sim;
                if (sim > best[j]) best[j] = sim;
            }
        for (int i = 0; i < k; i++) { printf("%ld %d %.10f\n", gid, i, best[i]); free(s[i]); }
        free(s); free(len); free(best);
    }
    return 0;
}
