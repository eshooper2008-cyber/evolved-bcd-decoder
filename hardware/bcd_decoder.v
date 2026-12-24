// The evolved circuit on its own: 14 gates, digits 0 to 9 only.
// seg[0] is segment a, seg[6] is segment g. 1 means on.
module bcd_decoder (
    input wire [3:0] in,
    output wire [6:0] seg
);

wire g0  = in[1] ^ in[3];
wire g2  = g0 ^ in[2];
wire g4  = ~(g0 | in[0]);
wire g5  = ~(g4 ^ in[3]);
wire g7  = ~in[0];
wire g9  = g2 ^ g7;
wire g11 = ~(in[0] | in[2]);

assign seg[0] = g0 | g9;
assign seg[1] = ~(g9 & in[2]);
assign seg[2] = ~(in[1] & g11);
assign seg[3] = g11 | g9;
assign seg[4] = seg[0] & g7;
assign seg[5] = ~(seg[1] & g5);
assign seg[6] = g4 ^ seg[3];

endmodule
