`default_nettype none

// =====================================================================
// FSM VENDING MACHINE HAI 
// =====================================================================
module tt_um_rick_vending_fsm (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,      // FSM hanya berpindah saat ena = 1
    input  wire       clk,
    input  wire       rst_n
);
    wire coin_in  = ui_in[0];
    wire valid5   = ui_in[1];
    wire valid10  = ui_in[2];
    wire btn_teh  = ui_in[3];
    wire btn_kopi = ui_in[4];

    localparam S0    = 3'b000,   // idle
               S1    = 3'b001,   // baca koin
               S2_5  = 3'b010,   // saldo Rp5.000
               S2_10 = 3'b011,   // saldo Rp10.000
               S3    = 3'b100,   // keluarkan teh (M3)
               S4    = 3'b101,   // keluarkan kopi (M4)
               S5    = 3'b110;   // refund

    reg [2:0] current_state, next_state;

    // State register
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)   current_state <= S0;
        else if (ena) current_state <= next_state;
    end

    // Next state logic
    always @(*) begin
        next_state = current_state;
        case (current_state)
            S0: if (coin_in) next_state = S1;
            S1: begin
                if (valid5)        next_state = S2_5;
                else if (valid10)  next_state = S2_10;
                else               next_state = S5;
            end
            S2_5: begin
                if (btn_kopi)      next_state = S4;
                else if (btn_teh)  next_state = S5;
            end
            S2_10: begin
                if (btn_teh)       next_state = S3;
                else if (btn_kopi) next_state = S5;
            end
            S3, S4, S5: next_state = S0;
            default:    next_state = S0;
        endcase
    end

    // Output logic (Moore)
    reg [7:0] out_reg;
    always @(*) begin
        case (current_state)
            S0:          out_reg = 8'b000_00000;
            S1:          out_reg = 8'b000_10000;
            S2_5, S2_10: out_reg = 8'b000_01000;
            S3:          out_reg = 8'b000_00100;
            S4:          out_reg = 8'b000_00010;
            S5:          out_reg = 8'b000_00001;
            default:     out_reg = 8'b000_00000;
        endcase
    end

    assign uo_out  = out_reg;
    assign uio_out = {5'b0, current_state};
    assign uio_oe  = 8'b0000_0111;
endmodule