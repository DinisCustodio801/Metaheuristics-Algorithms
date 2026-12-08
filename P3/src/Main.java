import java.io.*;
import java.util.*;

/**
 * Harness experimental do trabalho 3.
 *
 * Uso:
 *   java Main <algo|all> [opcoes]
 *
 * Algoritmos: nahc, msnahc, vna, msvna, sa, ga, all
 * Comando adicional: selftest (valida a avaliacao incremental nas instancias)
 *
 * Opcoes principais:
 *   --dir <pasta>          pasta das instancias (default: instances)
 *   --runs <n>             execucoes independentes (default: 30)
 *   --evals <n>            orcamento de avaliacoes (default: 10000000)
 *   --out <ficheiro>       CSV de resultados (default: results/results.csv)
 *   --conv <ficheiro>      CSV de convergencia (default: results/convergence.csv)
 *   --warmup <0|1>         execucao de aquecimento (default: 1)
 *   --seed <n>             semente base (default: 12345)
 *   --checkpoints <n>      pontos de convergencia (default: 100)
 *   --instances <lista>    instancias separadas por virgula (default: as 9)
 *   --sa-t0 <x>            temperatura inicial do SA (default: 1.0)
 *   --sa-tf <x>            temperatura final do SA (default: 0.01)
 *   --sa-len <n>           avaliacoes entre arrefecimentos (default: n)
 *   --sa-len-n <fator>     tempLength = fator * n (se > 0)
 *   --ga-pop <n>           tamanho da populacao (default: 100)
 *   --ga-pc <x>            probabilidade de crossover (default: 0.9)
 *   --ga-pm <x>            mutacao por gene (default: 1/n)
 *   --ga-tour <n>          tamanho do torneio (default: 2)
 *   --ga-elite <n>         elitismo (default: 1)
 *   --ga-xover <tipo>      one, two ou uniform (default: one)
 *   --ga-local <0|1>       procura local NAHC em cada individuo (default: 0)
 */
public class Main {
    static final String[] INSTANCES = {
        "uf20-01", "uf20-02", "uf20-03",
        "uf100-01", "uf100-02", "uf100-03",
        "uf250-01", "uf250-02", "uf250-03"
    };
    static final String[] ALGOS = {"nahc", "msnahc", "vna", "msvna", "sa", "ga"};

    static class Params {
        String dir = "instances";
        int runs = 30;
        long maxEvals = 10_000_000L;
        String out = "results/results.csv";
        String conv = "results/convergence.csv";
        boolean warmup = true;
        long baseSeed = 12345L;
        int checkpoints = 100;
        double saT0 = 1.0, saTf = 0.01;
        int saLen = 0;
        double saLenFactor = 0.0;           // >0 => tempLength = factor * n
        int gaPop = 100, gaTour = 2, gaElite = 1, gaXover = GA.ONE_POINT;
        double gaPc = 0.9, gaPm = 0.0;      // 0 => 1/n
        boolean gaLocal = false;            // true => GA memetico (GA + NAHC)
        List<String> instances = new ArrayList<>(Arrays.asList(INSTANCES));
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 0 || args[0].equals("--help") || args[0].equals("-h")) {
            usage();
            return;
        }

        String algo = args[0].toLowerCase();
        Params par = new Params();
        if (!parse(args, par)) return;

        if (algo.equals("selftest")) {
            SelfTest.run(par.dir, par.instances);
            return;
        }

        List<String> algos;
        if (algo.equals("all")) algos = Arrays.asList(ALGOS);
        else if (Arrays.asList(ALGOS).contains(algo)) algos = List.of(algo);
        else { System.out.println("Algoritmo desconhecido: " + algo); usage(); return; }

        File outFile = new File(par.out);
        File convFile = new File(par.conv);
        if (outFile.getParentFile() != null) outFile.getParentFile().mkdirs();
        if (convFile.getParentFile() != null) convFile.getParentFile().mkdirs();

        try (PrintWriter out = new PrintWriter(new BufferedWriter(new FileWriter(outFile)));
             PrintWriter conv = new PrintWriter(new BufferedWriter(new FileWriter(convFile)))) {
            out.println("algorithm,instance,run,seed,bestFit,m,evalsAtBest,cpuMsAtBest,totalEvals,totalCpuMs");
            conv.println("algorithm,instance,run,eval,bestFit");

            for (String a : algos) {
                if (par.warmup) warmup(a, par);
                for (String inst : par.instances)
                    runInstance(a, inst, par, out, conv);
            }
        }
        System.out.println("Resultados escritos em " + par.out + " e " + par.conv);
    }

    static boolean parse(String[] args, Params par) {
        for (int i = 1; i < args.length; i++) {
            String opt = args[i];
            try {
                switch (opt) {
                    case "--dir": par.dir = args[++i]; break;
                    case "--runs": par.runs = Integer.parseInt(args[++i]); break;
                    case "--evals": par.maxEvals = Long.parseLong(args[++i]); break;
                    case "--out": par.out = args[++i]; break;
                    case "--conv": par.conv = args[++i]; break;
                    case "--warmup": par.warmup = Integer.parseInt(args[++i]) != 0; break;
                    case "--seed": par.baseSeed = Long.parseLong(args[++i]); break;
                    case "--checkpoints": par.checkpoints = Integer.parseInt(args[++i]); break;
                    case "--sa-t0": par.saT0 = Double.parseDouble(args[++i]); break;
                    case "--sa-tf": par.saTf = Double.parseDouble(args[++i]); break;
                    case "--sa-len": par.saLen = Integer.parseInt(args[++i]); break;
                    case "--sa-len-n": par.saLenFactor = Double.parseDouble(args[++i]); break;
                    case "--ga-pop": par.gaPop = Integer.parseInt(args[++i]); break;
                    case "--ga-pc": par.gaPc = Double.parseDouble(args[++i]); break;
                    case "--ga-pm": par.gaPm = Double.parseDouble(args[++i]); break;
                    case "--ga-tour": par.gaTour = Integer.parseInt(args[++i]); break;
                    case "--ga-elite": par.gaElite = Integer.parseInt(args[++i]); break;
                    case "--ga-local": par.gaLocal = Integer.parseInt(args[++i]) != 0; break;
                    case "--ga-xover": {
                        String v = args[++i].toLowerCase();
                        if (v.equals("one") || v.equals("1")) par.gaXover = GA.ONE_POINT;
                        else if (v.equals("two") || v.equals("2")) par.gaXover = GA.TWO_POINT;
                        else if (v.equals("uniform") || v.equals("u") || v.equals("3")) par.gaXover = GA.UNIFORM;
                        else throw new IllegalArgumentException("tipo de crossover invalido: " + v);
                        break;
                    }
                    case "--instances": {
                        par.instances = new ArrayList<>();
                        for (String s : args[++i].split(",")) {
                            s = s.trim();
                            if (!s.isEmpty()) par.instances.add(s);
                        }
                        break;
                    }
                    default:
                        System.out.println("Opcao desconhecida: " + opt);
                        usage();
                        return false;
                }
            } catch (ArrayIndexOutOfBoundsException e) {
                System.out.println("Falta o valor da opcao " + opt);
                return false;
            } catch (NumberFormatException e) {
                System.out.println("Valor numerico invalido na opcao " + opt);
                return false;
            } catch (IllegalArgumentException e) {
                System.out.println(e.getMessage());
                return false;
            }
        }
        if (par.instances.isEmpty()) { System.out.println("Nenhuma instancia indicada."); return false; }
        if (par.runs < 1) { System.out.println("--runs deve ser >= 1."); return false; }
        if (par.maxEvals < 1) { System.out.println("--evals deve ser >= 1."); return false; }
        return true;
    }

    /** Uma execucao de aquecimento por algoritmo, na primeira instancia, nao contabilizada. */
    static void warmup(String algo, Params par) throws IOException {
        String inst = par.instances.get(0);
        MaxSat p = MaxSat.load(par.dir + File.separator + inst + ".cnf");
        p.initCheckpoints(par.maxEvals, 1);
        p.resetTracker();
        p.resetPerm();
        runAlgorithm(algo, p, new Random(987654L), par);
        System.out.println("Aquecimento: " + algo + " / " + inst);
    }

    static void runInstance(String algo, String inst, Params par,
                            PrintWriter out, PrintWriter conv) throws IOException {
        MaxSat p = MaxSat.load(par.dir + File.separator + inst + ".cnf");
        p.initCheckpoints(par.maxEvals, par.checkpoints);
        System.out.println("== " + algo + " / " + inst + " (n=" + p.n + ", m=" + p.m + ") ==");

        for (int run = 0; run < par.runs; run++) {
            p.resetTracker();
            p.resetPerm();
            Random r = new Random(par.baseSeed + run);

            long t0 = System.nanoTime();
            runAlgorithm(algo, p, r, par);
            long t1 = System.nanoTime();
            // SA e GA nao tem restarts: param exatamente no orcamento. NAHC/VNA param no
            // otimo local; MSNAHC/MSVNA seguem a regra do P2 (nenhum restart depois do limite).
            if ((algo.equals("sa") || algo.equals("ga")) && p.evals > par.maxEvals) {
                throw new IllegalStateException(algo + " / " + inst + " / run " + run
                        + ": orcamento excedido (" + p.evals + " > " + par.maxEvals + ")");
            }
            p.fillRemainingCheckpoints();

            double cpuAtBestMs = p.cpuAtBestNs / 1_000_000.0;
            double totalMs = (t1 - t0) / 1_000_000.0;

            out.printf(Locale.ROOT, "%s,%s,%d,%d,%d,%d,%d,%.6f,%d,%.6f%n",
                    algo, inst, run, par.baseSeed + run, p.bestFit, p.m,
                    p.evalsAtBest, cpuAtBestMs, p.evals, totalMs);
            for (int i = 0; i < p.cpEvals.length; i++)
                conv.printf(Locale.ROOT, "%s,%s,%d,%d,%d%n",
                        algo, inst, run, p.cpEvals[i], p.cpBest[i]);

            System.out.printf(Locale.ROOT, "  run %2d: best=%d/%d evals=%d cpu=%.3f ms%n",
                    run, p.bestFit, p.m, p.evals, totalMs);
        }
        out.flush();
        conv.flush();
    }

    static void runAlgorithm(String algo, MaxSat p, Random r, Params par) {
        switch (algo) {
            case "nahc":
                p.newRandom(r);
                NAHC.run(p, r);
                break;
            case "msnahc":
                MSNAHC.run(p, r, par.maxEvals);
                break;
            case "vna":
                p.newRandom(r);
                VNA.run(p, r, 3, Long.MAX_VALUE);
                break;
            case "msvna":
                MSVNA.run(p, r, 3, par.maxEvals);
                break;
            case "sa": {
                int len = par.saLen > 0 ? par.saLen
                        : (par.saLenFactor > 0 ? (int) Math.round(par.saLenFactor * p.n) : p.n);
                SA.run(p, r, par.maxEvals, par.saT0, par.saTf, len);
                break;
            }
            case "ga": {
                double pm = par.gaPm > 0 ? par.gaPm : 1.0 / p.n;
                GA.run(p, r, par.maxEvals, par.gaPop, par.gaPc, pm,
                        par.gaTour, par.gaElite, par.gaXover, par.gaLocal);
                break;
            }
            default:
                throw new IllegalArgumentException("Algoritmo desconhecido: " + algo);
        }
    }

    static void usage() {
        System.out.println("Uso: java Main <nahc|msnahc|vna|msvna|sa|ga|all|selftest> [opcoes]");
        System.out.println("  --dir <pasta>        pasta das instancias (default: instances)");
        System.out.println("  --runs <n>           execucoes independentes (default: 30)");
        System.out.println("  --evals <n>          orcamento de avaliacoes (default: 10000000)");
        System.out.println("  --out <ficheiro>     CSV de resultados (default: results/results.csv)");
        System.out.println("  --conv <ficheiro>    CSV de convergencia (default: results/convergence.csv)");
        System.out.println("  --warmup <0|1>       aquecimento (default: 1)");
        System.out.println("  --seed <n>           semente base (default: 12345)");
        System.out.println("  --checkpoints <n>    pontos de convergencia (default: 100)");
        System.out.println("  --instances <lista>  instancias separadas por virgula");
        System.out.println("  --sa-t0 <x> --sa-tf <x> --sa-len <n> --sa-len-n <fator>");
        System.out.println("  --ga-pop <n> --ga-pc <x> --ga-pm <x> --ga-tour <n> --ga-elite <n>");
        System.out.println("  --ga-xover <one|two|uniform>  --ga-local <0|1>");
        System.out.println("  selftest             valida setAssignment, delta e flip nas instancias");
    }
}
