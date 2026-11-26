import java.util.*;

/**
 * Genetic Algorithm (GA) para MAXSAT.
 *
 * Representação binária (um gene por variável). População geracional com
 * elitismo, seleção por torneio, crossover (um ponto, dois pontos ou uniforme)
 * e mutação bit-flip. Cada indivíduo avaliado conta como uma avaliação da
 * função objetivo; a avaliação é incremental, reutilizando os contadores de
 * literais verdadeiros do MaxSat.
 */
public class GA {
    public static final int ONE_POINT = 0;
    public static final int TWO_POINT = 1;
    public static final int UNIFORM = 2;

    static class Individual {
        boolean[] genes;
        int fit;
    }

    /**
     * @param popSize        tamanho da população
     * @param pc             probabilidade de crossover
     * @param pm             probabilidade de mutação por gene
     * @param tournamentSize tamanho do torneio
     * @param elitism        número de melhores indivíduos copiados sem alteração
     * @param crossoverType  ONE_POINT, TWO_POINT ou UNIFORM
     * @param useLocalSearch aplica NAHC a cada indivíduo (variante memética)
     */
    static void run(MaxSat p, Random r, long maxEvals, int popSize, double pc,
                    double pm, int tournamentSize, int elitism, int crossoverType,
                    boolean useLocalSearch) {
        int n = p.n;
        int mu = Math.max(2, popSize);
        int elite = Math.max(0, Math.min(elitism, mu - 1));
        int tour = Math.max(2, tournamentSize);
        double xover = Math.max(0.0, Math.min(1.0, pc));
        double mut = Math.max(0.0, Math.min(1.0, pm));

        Individual[] pop = new Individual[mu];

        // ---- população inicial ----
        for (int i = 0; i < mu; i++) {
            Individual ind = new Individual();
            ind.genes = new boolean[n];
            if (i == 0) {
                p.newRandom(r);                       // conta 1 avaliação e regista
                p.copyAssignment(ind.genes);
                ind.fit = p.fit;
            } else {
                for (int v = 0; v < n; v++) ind.genes[v] = r.nextBoolean();
                p.setAssignment(ind.genes);           // avaliação incremental
                p.evals++;
                p.record();
                ind.fit = p.fit;
            }
            if (useLocalSearch && p.bestFit < p.m && p.evals < maxEvals) {
                NAHC.run(p, r, maxEvals);             // procura local (Lamarckiana)
                p.copyAssignment(ind.genes);
                ind.fit = p.fit;
            }
            pop[i] = ind;
            if (p.bestFit >= p.m || p.evals >= maxEvals) { p.fillCheckpoints(); return; }
        }

        // ---- gerações ----
        while (p.evals < maxEvals && p.bestFit < p.m) {
            Individual[] next = new Individual[mu];

            // elitismo: os melhores passam intactos (não são reavaliados)
            int[] eliteIdx = bestIndices(pop, elite);
            for (int e = 0; e < elite; e++) next[e] = copyIndividual(pop[eliteIdx[e]]);

            int i = elite;
            for (; i < mu; i++) {
                Individual a = tournament(pop, r, tour);
                Individual b = tournament(pop, r, tour);
                Individual child = new Individual();
                child.genes = new boolean[n];
                crossover(a, b, child, r, xover, crossoverType);
                mutate(child, r, mut);

                p.setAssignment(child.genes);         // avaliação incremental
                p.evals++;
                p.record();
                if (useLocalSearch && p.bestFit < p.m && p.evals < maxEvals) {
                    NAHC.run(p, r, maxEvals);         // procura local (Lamarckiana)
                    p.copyAssignment(child.genes);
                }
                child.fit = p.fit;
                next[i] = child;

                if (p.evals >= maxEvals || p.bestFit >= p.m) { i++; break; }
            }

            // se o orçamento terminou a meio da geração, completa com cópias
            for (; i < mu; i++) next[i] = copyIndividual(pop[i]);
            pop = next;
        }
        p.fillCheckpoints();
    }

    /** Índices dos k melhores indivíduos (seleção parcial). */
    private static int[] bestIndices(Individual[] pop, int k) {
        int[] idx = new int[pop.length];
        for (int i = 0; i < idx.length; i++) idx[i] = i;
        for (int i = 0; i < k; i++) {
            int best = i;
            for (int j = i + 1; j < idx.length; j++)
                if (pop[idx[j]].fit > pop[idx[best]].fit) best = j;
            int t = idx[i]; idx[i] = idx[best]; idx[best] = t;
        }
        int[] out = new int[k];
        System.arraycopy(idx, 0, out, 0, k);
        return out;
    }

    private static Individual copyIndividual(Individual ind) {
        Individual c = new Individual();
        c.genes = ind.genes.clone();
        c.fit = ind.fit;
        return c;
    }

    /** Torneio com reposição: escolhe s indivíduos e devolve o melhor. */
    private static Individual tournament(Individual[] pop, Random r, int s) {
        Individual best = pop[r.nextInt(pop.length)];
        for (int i = 1; i < s; i++) {
            Individual cand = pop[r.nextInt(pop.length)];
            if (cand.fit > best.fit) best = cand;
        }
        return best;
    }

    private static void crossover(Individual a, Individual b, Individual child, Random r,
                                  double pc, int type) {
        int n = a.genes.length;
        if (r.nextDouble() >= pc || n < 2) {
            System.arraycopy(a.genes, 0, child.genes, 0, n);
            return;
        }
        if (type == UNIFORM) {
            for (int v = 0; v < n; v++)
                child.genes[v] = r.nextBoolean() ? a.genes[v] : b.genes[v];
        } else if (type == TWO_POINT && n >= 3) {
            int c1 = 1 + r.nextInt(n - 1);
            int c2 = 1 + r.nextInt(n - 1);
            if (c1 > c2) { int t = c1; c1 = c2; c2 = t; }
            for (int v = 0; v < n; v++)
                child.genes[v] = (v >= c1 && v < c2) ? b.genes[v] : a.genes[v];
        } else { // ONE_POINT
            int cut = 1 + r.nextInt(n - 1);
            for (int v = 0; v < n; v++)
                child.genes[v] = v < cut ? a.genes[v] : b.genes[v];
        }
    }

    private static void mutate(Individual ind, Random r, double pm) {
        if (pm <= 0) return;
        for (int v = 0; v < ind.genes.length; v++)
            if (r.nextDouble() < pm) ind.genes[v] = !ind.genes[v];
    }
}
