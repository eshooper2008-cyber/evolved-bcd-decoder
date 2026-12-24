# A circuit that designed itself

I made an FPGA **evolve** its own circuit. Nobody told it which gates to use. It made random changes, kept the good ones, and in **under 1 second** it had a working number display decoder made of **14 gates**.

![The final circuit counting from 0 to 9](images/circuit.svg)

| | |
|---|---|
| **Job** | Turn a 4-bit number (0 to 9) into the 7 segments of a number display |
| **Result** | 70 out of 70 segments correct |
| **Size** | 14 gates (one of them is just a NOT) |
| **Tries needed** | 5,004,520 |
| **Time on the board** | about 0.74 seconds |
| **Board** | Sipeed Tang Nano 20K |

**Contents:** [The job](#1-the-job) · [The idea](#2-the-idea) · [The genome](#3-the-genome) · [Changing it](#4-changing-the-genome) · [Scoring it](#5-scoring) · [Watch it evolve](#6-watch-it-evolve) · [Why it used fewer gates](#7-why-it-used-only-14-gates) · [Luck](#8-how-much-was-luck) · [The final circuit](#9-the-final-circuit) · [What did not work](#10-what-did-not-work) · [Run it yourself](#11-run-it-yourself)

---

## 1. The job

A number display has 7 bars, called **a** to **g**. To show a 3, you turn on a, b, c, d and g.

```
   aaa
  f   b
  f   b
   ggg
  e   c
  e   c
   ddd
```

A computer stores the number 3 as 4 bits: `0011`. Something has to turn those 4 bits into the right bars. That something is a **BCD to 7-segment decoder**.

Normally a person designs it, or you buy a chip like the CD4511. I wanted to see if a circuit could work it out by itself.

## 2. The idea

It works like evolution in nature:

![One round of evolution](images/loop.svg)

- The **parent** is the best circuit so far.
- A **kid** is a copy of the parent with a few random changes.
- If the kid is as good or better, it becomes the new parent. If not, it is thrown away.

An FPGA is a chip you can rewire with code, so the whole loop runs in real hardware. It makes one kid and tests it on all 10 digits **in a single clock tick**.

This method has a name: **Cartesian Genetic Programming**.

## 3. The genome

The genome is the list of instructions for building the circuit. There are 20 gates, and each gate needs 13 bits:

$$20 \text{ gates} \times 13 \text{ bits} = 260 \text{ bits}$$

![One gate is 13 bits](images/gate_bits.svg)

The first part picks the **type** of gate:

| Number | Gate | Gives a 1 when |
|---|---|---|
| 0 | AND | both inputs are 1 |
| 1 | OR | at least one input is 1 |
| 2 | NAND | not both are 1 |
| 3 | NOR | both are 0 |
| 4 | XOR | the inputs are different |
| 5 | XNOR | the inputs are the same |
| 6 | A | input A is 1 (just a wire) |
| 7 | B | input B is 1 (just a wire) |

The other two parts pick **where the inputs come from**:

| Number | Means |
|---|---|
| 0 to 3 | one of the 4 input bits, `in0` to `in3` |
| 4 and up | the output of gate (number − 4) |

So a pick of `14` means gate 10.

### No loops allowed

If gate 5 fed gate 2 and gate 2 fed gate 5, the circuit would chase its own tail. To stop that, a gate can only read gates that come **before** it. Any other pick reads as 0.

![A gate can only look back](images/mask.svg)

In Verilog that is one small mask:

```verilog
all & ~(32'd4294967295 << (i+4))
```

The last 7 gates are wired straight to the display. Gate 13 is segment a, and gate 19 is segment g.

## 4. Changing the genome

To make a kid, pick 3 random spots in the genome and flip those bits. This movie shows real kids from the winning run:

![Bits flipping in the genome](images/mutation.svg)

One flipped bit can change a gate's type, or move one of its wires.

Here is the whole run sped up, all 5 million kids. The digits on the right are what the circuit shows at that moment:

![The whole genome evolving quickly](images/mutation_fast.svg)

The random spots come from a 64-bit number called `r`. Every tick it gets scrambled with shifts and XORs (this is called **xorshift**):

```verilog
wire [63:0] r1 = r ^ (r << 13);
wire [63:0] r2 = r1 ^ (r1 >> 7);
r <= r2 ^ (r2 << 17);
```

It is not truly random. The same starting number always gives the same run. The final build starts at `r = 1`. It can never start at 0, because scrambling 0 only ever gives 0.

## 5. Scoring

There are 10 digits with 7 segments each:

$$10 \times 7 = 70 \text{ points}$$

One point for every segment that is right. The FPGA has 10 copies of the circuit side by side, one for each digit, so the whole test happens at once.

The rule for keeping a kid is one line:

```verilog
if (!done && score >= best_score)
```

The `>=` matters a lot. It means **ties are kept too**. A tie is a circuit that is different but just as good, so the design keeps wandering around instead of standing still. That is called **neutral drift**.

## 6. Watch it evolve

This is the real winning run, replayed. Each step is a moment when the score went up.

![The circuit learning to count](images/evolution.svg)

The score went up quickly at first. The last few points took nearly all the time:

![Score and gates used over time](images/progress.svg)

- After **523** kids it had 56 out of 70.
- Then it was stuck at 56 for about **31,000** kids.
- Going from 69 to 70 took more than **2.6 million** kids, over half of the whole run.

Almost every kid was worse than its parent. Out of 5 million, only **26** were better:

![What happened to all the kids](images/fate.svg)

## 7. Why it used only 14 gates

It had 20 gates to use. It finished with 14, and nobody asked it to save gates. The score does not care.

There are three reasons:

1. **Many wires go nowhere.** A pick that points forward reads as 0, so lots of gates never get useful inputs.
2. **Nothing forces a gate to be used.** A gate only matters if one of the 7 outputs can be traced back to it.
3. **Small circuits are harder to break.** Changing a used gate usually ruins something. Changing an unused gate does nothing, so the kid survives.

The unused gates still help. They keep changing for free in the background, and sometimes one of them turns out to be just what the circuit needs. They work a bit like spare DNA.

## 8. How much was luck?

To find out, I ran a PC copy of the same design with 40 different starting numbers (`r` = 1 to 40):

![Time taken by 40 starts](images/starts.svg)

34 of the 40 solved it before the limit. The other 6 were stuck at 69 out of 70. Starting at 1 was one of the faster ones.

![Gates used by each answer](images/gates_used.svg)

Most answers used 16 or 17 gates. Only 2 of the 34 used just 14, so **14 was a lucky result**, not what you get every time.

### Is 14 the smallest possible?

I do not know. I also searched on a PC with fewer gates to work with:

| Setup | Result |
|---|---|
| 14 gates, last 7 are the outputs | solved |
| 13 gates, last 7 are the outputs | not found in over 1.6 billion tries |
| 12 gates, outputs can come from any gate | solved |
| 11 gates, outputs can come from any gate | not found in about 900 million tries |

Not finding one does not prove it is impossible.

## 9. The final circuit

| Gate | Does | Segment |
|---|---|---|
| g0 | in1 XOR in3 | |
| g2 | g0 XOR in2 | |
| g4 | g0 NOR in0 | |
| g5 | g4 XNOR in3 | |
| g7 | NOT in0 | |
| g9 | g2 XOR g7 | |
| g11 | in0 NOR in2 | |
| g13 | g0 OR g9 | **a** |
| g14 | g9 NAND in2 | **b** |
| g15 | in1 NAND g11 | **c** |
| g16 | g11 OR g9 | **d** |
| g17 | g13 AND g7 | **e** |
| g18 | g14 NAND g5 | **f** |
| g19 | g4 XOR g16 | **g** |

Gates 1, 3, 6, 8, 10 and 12 are not used.

It shares parts in ways a person might not think of. For example, g9 helps make segments a, b and d directly, and then e, f and g through other gates.

**What it cannot do:** inputs 10 to 15 show nonsense shapes, because it was never tested on them. A real CD4511 also blanks those inputs, remembers its last number, and has a lamp test, so counting gates against it is not a fair fight.

The circuit on its own is in [`hardware/bcd_decoder.v`](hardware/bcd_decoder.v).

## 10. What did not work

- **Two kids at once, tested on 16 patterns.** It needed 22,207 logic cells and the chip has 20,736. One kid and 10 digits uses only 7,607.
- **Stopping when the score was exactly the target.** The score can jump over a number, so `==` could miss it. `>=` fixed that.
- **Starting the random number at 0.** It stays 0 forever, so the same bit flips every time.
- **Adding the letters A to F.** In PC tests, 20 gates got stuck at 106 or 107 out of 112. With 28 gates, 1 of 4 tries solved it.

## 11. Run it yourself

### On a Tang Nano 20K

1. Make a new Gowin project for `GW2AR-LV18QN88C8/I7`.
2. Add [`hardware/top.v`](hardware/top.v) and [`hardware/pins.cst`](hardware/pins.cst), then build it.
3. Install the serial library: `python -m pip install pyserial`
4. Change `COM4` in [`python/read.py`](python/read.py) to your board's port, and run it.
5. Now program the board. The LED turns on when it is done, and the circuit prints on your PC.

Start `read.py` first, because the board only sends the genome once.

| Build | |
|---|---|
| Logic used | 7,607 of 20,736 (37%) |
| Evolution clock | 6.75 MHz |
| Fastest safe clock | about 9.3 MHz |

### Without a board

This checks the final genome on all 10 digits. It only needs Python:

```
python python/check.py
```

### What is in here

| File | What it is |
|---|---|
| `hardware/top.v` | The whole evolving design |
| `hardware/pins.cst` | Which pins it uses |
| `hardware/bcd_decoder.v` | Just the final 14 gates |
| `python/read.py` | Gets the genome from the board |
| `python/check.py` | Tests a genome and prints its gates |
| `simulation/evolve.cs` | Fast PC copy of the design (C#) |
| `simulation/run_r1.txt` | Log of the winning run |
| `simulation/runs_1_to_40.txt` | Log of the 40 starts |
| `simulation/make_images.py` | Draws every picture on this page |

The movies are not made up. The PC copy starts from the same number as the board, and it ended with exactly the same 20 gates that the board sent back.
