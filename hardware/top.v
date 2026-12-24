module top (
    input wire clk,
    output wire tx,
    output wire led
);

reg [3:0] div = 0;
always @(posedge clk) div <= div + 1;
wire slow = div[3];
wire evo_clk = div[1];

reg [63:0] r = 64'd1;
wire [63:0] r1 = r ^ (r << 13);
wire [63:0] r2 = r1 ^ (r1 >> 7);

reg [259:0] parent = 0;
reg [6:0] best_score = 0;
wire done = (best_score >= 70);

wire [259:0] child;
wire [6:0] score;

tester t0 (parent, r[31:0], child, score);

always @(posedge evo_clk) begin
    r <= r2 ^ (r2 << 17);
    if (!done && score >= best_score) begin
        parent <= child;
        best_score <= score;
    end
end

send s (slow, done, parent, tx);
assign led = ~done;

endmodule


module tester (
    input wire [259:0] head_genome,
    input wire [31:0] r,
    output wire [259:0] child_genome,
    output reg [6:0] score
);

assign child_genome = head_genome ^ (260'd1 << (r[9:0]   % 260))
                                  ^ (260'd1 << (r[19:10] % 260))
                                  ^ (260'd1 << (r[29:20] % 260));

wire [39:0] patterns = 40'h9876543210;
wire [69:0] answer;

genvar j;
for (j=0;j<10;j = j+1) begin : test
    wire [19:0] outs;
    gates20 u (child_genome, patterns[j*4+3:j*4], outs);
    assign answer[j*7+6:j*7] = outs[19:13];
end

wire [69:0] correct = {
    7'b1101111,
    7'b1111111,
    7'b0000111,
    7'b1111101,
    7'b1101101,
    7'b1100110,
    7'b1001111,
    7'b1011011,
    7'b0000110,
    7'b0111111
};

integer w;
always @(*) begin
    score = 0;
    for (w=0;w<70;w = w+1)
        score = score + (answer[w] == correct[w]);
end

endmodule


module gates20 (
    input wire [259:0] genomes,
    input wire [3:0] in,
    output wire [19:0] outs
);

wire [31:0] all = {8'd0,outs,in};

genvar i;
for (i=0;i<20;i = i+1) begin : g
    gate u (genomes[13*i+12:i*13], all & ~(32'd4294967295 << (i+4)), outs[i]);
end

endmodule


module gate (
    input wire [12:0] genome,
    input wire [31:0] inputs,
    output reg outputs
);

wire in_a = inputs[genome[4:0]];
wire in_b = inputs[genome[9:5]];

always @(*) begin
    case (genome[12:10])
        3'b000: outputs = in_a & in_b;
        3'b001: outputs = in_a | in_b;
        3'b010: outputs = ~(in_a & in_b);
        3'b011: outputs = ~(in_a | in_b);
        3'b100: outputs = in_a ^ in_b;
        3'b101: outputs = ~(in_a ^ in_b);
        3'b110: outputs = in_a;
        3'b111: outputs = in_b;
    endcase
end

endmodule


module send (
    input wire clk,
    input wire done,
    input wire [259:0] genome,
    output wire tx
);

reg [329:0] data = ~330'd0;
reg [7:0] timer = 0;
reg sent = 0;
wire [263:0] full = {4'd0, genome};

assign tx = data[0];

integer i;
always @(posedge clk) begin
    if (done && !sent) begin
        for (i=0;i<33;i = i+1)
            data[i*10 +: 10] <= {1'b1, full[i*8 +: 8], 1'b0};
        sent <= 1;
        timer <= 0;
    end else if (timer == 175) begin
        timer <= 0;
        data <= {1'b1, data[329:1]};
    end else
        timer <= timer + 1;
end

endmodule
