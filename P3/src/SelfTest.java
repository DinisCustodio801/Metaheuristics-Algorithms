import java.io.*;
import java.util.*;

/**
 * Autoteste da avaliacao incremental de MaxSat.
 *
 * Para cada instancia, compara o fitness e os contadores mantidos de forma
 * incremental com uma avaliacao completa da formula. Testa setAssignment, delta
 * e flip, incluindo centenas de flips aleatorios e reposicoes de atribuicoes.
 */
public class SelfTest {

    /** Avaliacao completa, independente de cnt/fit. */
    private static int fullFitness(MaxSat p) {
        int f = p.alwaysSat;
        for (int[] c : p.clauses) {
            for (int lit : c) {
                if ((lit > 0) == p.x[Math.abs(lit) - 1]) { f++; break; }
            }
        }
        return f;
    }

    /** Contador de literais verdadeiros de uma clausula, por avaliacao completa. */
    private static int fullCount(MaxSat p, int clause) {
        int k = 0;
        for (int lit : p.clauses[clause])
            if ((lit > 0) == p.x[Math.abs(lit) - 1]) k++;
        return k;
    }

    /** Verifica fitness, contadores, atribuicao e numero de clausulas. */
    private static void checkState(MaxSat p, String where) {
        int f = fullFitness(p);
        if (p.fit != f) {
            throw new AssertionError(where + ": fit=" + p.fit + " != avaliacao completa=" + f);
        }
        for (int c = 0; c < p.clauses.length; c++) {
            int expected = fullCount(p, c);
            if (p.cnt[c] != expected) {
                throw new AssertionError(where + ": cnt[" + c + "]=" + p.cnt[c]
                        + " != " + expected);
            }
        }
        if (p.fit < 0 || p.fit > p.m) {
            throw new AssertionError(where + ": fitness fora de [0,m]: " + p.fit);
        }
    }

    private static void checkAssignment(MaxSat p, boolean[] g, String where) {
        for (int v = 0; v < p.n; v++) {
            if (p.x[v] != g[v])
                throw new AssertionError(where + ": x[" + v + "] difere da atribuicao pedida");
        }
    }

    public static void run(String dir, List<String> instances) throws IOException {
        long deltaChecks = 0, flipChecks = 0, setChecks = 0;
        Random r = new Random(20261205L);

        for (String inst : instances) {
            MaxSat p = MaxSat.load(dir + File.separator + inst + ".cnf");
            p.newRandom(r);                       // inicializa cnt/fit de forma consistente
            checkState(p, inst + " inicial");

            // 1) setAssignment a partir de atribuicoes aleatorias
            boolean[] g = new boolean[p.n];
            for (int t = 0; t < 20; t++) {
                for (int v = 0; v < p.n; v++) g[v] = r.nextBoolean();
                p.setAssignment(g);
                checkAssignment(p, g, inst + " setAssignment " + t);
                checkState(p, inst + " setAssignment " + t);
                setChecks++;
            }

            // 2) delta e flip em todas as variaveis, em varias passagens aleatorias
            for (int pass = 0; pass < 5; pass++) {
                for (int q = 0; q < p.n; q++) {
                    int v = r.nextInt(p.n);
                    int before = fullFitness(p);
                    int d = p.delta(v);
                    p.flip(v);
                    checkState(p, inst + " flip " + pass + "/" + q);
                    int after = fullFitness(p);
                    if (after - before != d) {
                        throw new AssertionError(inst + " delta(v=" + v + ")=" + d
                                + " mas variacao completa=" + (after - before));
                    }
                    deltaChecks++;
                    flipChecks++;
                }
            }

            // 3) setAssignment de volta a atribuicoes aleatorias (estado nao inicial)
            for (int t = 0; t < 10; t++) {
                for (int v = 0; v < p.n; v++) g[v] = r.nextBoolean();
                p.setAssignment(g);
                checkAssignment(p, g, inst + " setAssignment final " + t);
                checkState(p, inst + " setAssignment final " + t);
                setChecks++;
            }
            System.out.println("  " + inst + ": OK (n=" + p.n + ", m=" + p.m + ")");
        }

        System.out.println("SELFTEST OK: " + instances.size() + " instancias, "
                + setChecks + " setAssignment, " + deltaChecks + " delta, "
                + flipChecks + " flips verificados contra avaliacao completa.");
    }
}
