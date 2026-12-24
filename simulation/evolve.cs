// Fast copy of the FPGA design, used to record and check runs on a PC.
// Usage: evolve.exe <first r> <last r> <max million kids>
// With only one r, it also saves the genome along the way.
using System;
using System.Text;
using System.Threading.Tasks;

static class Evolve
{
    static readonly int[] Digits = { 0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F };

    static int Ones(int x) { int n = 0; while (x != 0) { x &= x - 1; n++; } return n; }

    // Each int holds one signal for all 10 digits at once (bit d = digit d).
    static int Score(int[] g, int[] s, int[] want)
    {
        for (int i = 0; i < 20; i++)
        {
            int x = g[i] & 31, y = (g[i] >> 5) & 31;
            int a = x < i + 4 ? s[x] : 0, b = y < i + 4 ? s[y] : 0, o;
            switch (g[i] >> 10)
            {
                case 0: o = a & b; break;
                case 1: o = a | b; break;
                case 2: o = ~(a & b); break;
                case 3: o = ~(a | b); break;
                case 4: o = a ^ b; break;
                case 5: o = ~(a ^ b); break;
                case 6: o = a; break;
                default: o = b; break;
            }
            s[i + 4] = o & 1023;
        }
        int score = 70;
        for (int k = 0; k < 7; k++) score -= Ones(s[17 + k] ^ want[k]);
        return score;
    }

    static int Used(int[] g)
    {
        int live = 0x7F << 13;
        for (int i = 19; i >= 0; i--)
        {
            if ((live >> i & 1) == 0) continue;
            int t = g[i] >> 10, x = g[i] & 31, y = (g[i] >> 5) & 31;
            if (t != 7 && x >= 4 && x < i + 4) live |= 1 << (x - 4);
            if (t != 6 && y >= 4 && y < i + 4) live |= 1 << (y - 4);
        }
        return Ones(live);
    }

    static string Run(ulong r, long max, bool genomes)
    {
        int[] g = new int[20], s = new int[24], want = new int[7], p = new int[3];
        for (int d = 0; d < 10; d++)
        {
            for (int k = 0; k < 7; k++) want[k] |= (Digits[d] >> k & 1) << d;
            for (int b = 0; b < 4; b++) s[b] |= (d >> b & 1) << d;
        }
        ulong start = r;
        int best = 0;
        long better = 0, same = 0, worse = 0, kid = 0;
        double next = 1;
        var log = new StringBuilder();
        while (best < 70 && kid < max)
        {
            kid++;
            uint q = (uint)r;
            for (int k = 0; k < 3; k++)
            {
                p[k] = (int)((q >> (10 * k) & 1023) % 260);
                g[p[k] / 13] ^= 1 << (p[k] % 13);
            }
            int score = Score(g, s, want);
            bool up = score > best;
            if (up) better++;
            else if (score == best) same++;
            else worse++;
            if (score >= best) best = score;
            else for (int k = 0; k < 3; k++) g[p[k] / 13] ^= 1 << (p[k] % 13);
            if (up) log.Append("up " + start + " " + kid + " " + best + " " + Used(g) + " " + string.Join(",", g) + "\n");
            if (kid >= next) { log.Append("at " + start + " " + kid + " " + best + " " + Used(g) + (genomes ? " " + string.Join(",", g) : "") + "\n"); next = next * 1.15 + 1; }
            r ^= r << 13; r ^= r >> 7; r ^= r << 17;
        }
        log.Append("end " + start + " " + kid + " " + best + " " + Used(g) + " " + better + " " + same + " " + worse + "\n");
        return log.ToString();
    }

    static void Main(string[] a)
    {
        int first = int.Parse(a[0]), last = int.Parse(a[1]);
        long max = long.Parse(a[2]) * 1000000;
        var o = new ParallelOptions { MaxDegreeOfParallelism = 8 };
        var text = new string[last - first + 1];
        Parallel.For(first, last + 1, o, i => { text[i - first] = Run((ulong)i, max, first == last); });
        foreach (string t in text) Console.Write(t);
    }
}
