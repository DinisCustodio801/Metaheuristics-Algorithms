import java.util.*;

/**
 * Simulated Annealing (SA) para MAXSAT.
 *
 * Vizinhança de 1 bit escolhida uniformemente ao acaso. Um vizinho que não piora
 * é aceite sempre; um vizinho que piora d unidades é aceite com probabilidade
 * exp(d/T) (critério de Metropolis, formulado para maximização). A temperatura
 * decresce geometricamente, T <- alpha*T, a cada tempLength avaliações, até um
 * valor final tf. O número de passos de arrefecimento é calculado a partir do
 * orçamento total de avaliações, pelo que o arrefecimento acompanha o orçamento.
 */
public class SA {

    /**
     * @param t0          temperatura inicial
     * @param tf          temperatura final
     * @param tempLength  avaliações entre atualizações de temperatura
     */
    static void run(MaxSat p, Random r, long maxEvals, double t0, double tf, int tempLength) {
        p.newRandom(r);
        if (p.bestFit >= p.m || p.evals >= maxEvals) { p.fillCheckpoints(); return; }

        int len = Math.max(1, tempLength);
        long steps = Math.max(1L, maxEvals / len);
        double alpha = Math.pow(tf / t0, 1.0 / steps);
        double t = t0;
        long nextCooling = p.evals + len;

        while (p.evals < maxEvals && p.bestFit < p.m) {
            int v = r.nextInt(p.n);
            int d = p.delta(v);
            p.evals++;                                   // 1 avaliação por vizinho proposto

            if (d >= 0 || r.nextDouble() < Math.exp(d / t)) {
                p.flip(v);
            }
            p.record();                                  // checkpoints em todas as avaliacoes

            if (p.evals >= nextCooling) {
                t *= alpha;
                nextCooling += len;
            }
        }
        p.fillCheckpoints();
    }
}
