import java.util.*;

/** Next Ascent Hillclimbing, vizinhanca de 1 bit, ordem aleatoria (Q1). */
public class NAHC {
    /** Sobe a partir da solucao atual de p ate um otimo local (ou ao otimo global). */
    static void run(MaxSat p, Random r) {
        run(p, r, Long.MAX_VALUE);
    }

    /** Variante com limite de avaliacoes (usada pela procura local do GA memetico). */
    static void run(MaxSat p, Random r, long maxEvals) {
        if (p.evals >= maxEvals) { p.fillCheckpoints(); return; }
        boolean improved;
        do {
            improved = false;
            p.shufflePerm(r);                     // nova ordem aleatoria da vizinhanca
            for (int i = 0; i < p.n; i++) {
                if (p.evals >= maxEvals) { p.fillCheckpoints(); return; }
                int v = p.perm[i];
                p.evals++;                        // 1 avaliacao por vizinho visitado
                if (p.delta(v) > 0) {             // vizinho melhor? (sem fazer flip)
                    p.flip(v);                    // aceita o primeiro que melhora
                    p.record();
                    improved = true;
                    break;
                }
                p.record();                       // checkpoints em todas as avaliacoes
            }
        } while (improved && p.fit < p.m && p.evals < maxEvals);
        p.fillCheckpoints();
    }
}
