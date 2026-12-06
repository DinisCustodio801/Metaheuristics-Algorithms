import java.util.*;

/** Variable Neighbourhood Ascent com vizinhancas de 1 a kMax bits (Q3). */
public class VNA {
    private static final int NONE = 0;
    private static final int IMPROVED = 1;
    private static final int ABORTED = 2;

    /**
     * Sobe a partir da solucao atual de p. Usa N1, depois N2, ... ate Nk (distancia de
     * Hamming exatamente k). Quando melhora com Nk, volta a N1. Termina quando nenhuma
     * das vizinhancas melhora ou quando o orcamento de avaliacoes se esgota.
     */
    static void run(MaxSat p, Random r, int kMax, long maxEvals) {
        int k = 1;
        while (k <= kMax && p.fit < p.m && p.evals < maxEvals) {
            p.shufflePerm(r);
            int result = (k == 1) ? step1(p, maxEvals) : explore(p, k, 0, 1, p.fit, maxEvals);
            if (result == IMPROVED) k = 1;
            else if (result == ABORTED) break;
            else k++;
        }
        p.fillCheckpoints();
    }

    /** Vizinhanca de 1 bit: usa delta (sem fazer flip nos vizinhos rejeitados). */
    private static int step1(MaxSat p, long maxEvals) {
        for (int i = 0; i < p.n; i++) {
            if (p.evals >= maxEvals) return ABORTED;
            int v = p.perm[i];
            p.evals++;
            if (p.delta(v) > 0) {
                p.flip(v);
                p.record();
                return IMPROVED;
            }
            p.record();                    // preenche checkpoints mesmo sem melhoria
        }
        return NONE;
    }

    /**
     * Vizinhanca de k bits: escolhe k posicoes i1 < i2 < ... < ik da permutacao.
     * Faz flip ao descer na recursao e desfaz ao subir; so as folhas contam como avaliacao.
     * Se encontra melhoria, devolve IMPROVED e deixa os flips aplicados. Se o orcamento
     * termina a meio, desfaz todos os flips pendentes e devolve ABORTED.
     */
    private static int explore(MaxSat p, int k, int start, int depth, int base, long maxEvals) {
        for (int i = start; i <= p.n - (k - depth + 1); i++) {
            if (p.evals >= maxEvals) return ABORTED;
            int v = p.perm[i];
            p.flip(v);
            int result;
            if (depth == k) {
                p.evals++;
                p.record();                // actualiza bestFit e checkpoints nesta avaliacao
                result = (p.fit > base) ? IMPROVED : NONE;
            } else {
                result = explore(p, k, i + 1, depth + 1, base, maxEvals);
            }
            if (result != NONE) {
                if (result == ABORTED) p.flip(v);   // desfaz flips pendentes
                return result;
            }
            p.flip(v);
        }
        return NONE;
    }
}
