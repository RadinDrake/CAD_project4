module controller(
    input clk,
    input rst,
    input sample_en,
    output reg ld_s,
    output reg ld_y,
    output reg ld_x,
    output reg ld_acc,
    output reg clr_acc,
    output reg [1:0] sel_mul,
    output reg sel_op,
    output reg [1:0] sel_coef,
    output reg sel_add,
    output reg y_valid
);

    parameter IDLE = 3'd0, OP1 = 3'd1, OP2 = 3'd2, OP3 = 3'd3, RND = 3'd4, UPD = 3'd5;
    reg [2:0] state;

    always @(posedge clk) begin
        if (rst)
            state <= IDLE;
        else begin
            case (state)
                IDLE:    if (sample_en) state <= OP1;
                OP1:      state <= OP2;
                OP2:      state <= OP3;
                OP3:      state <= RND;
                RND:     state <= UPD;
                UPD:     state <= IDLE;
                default: state <= IDLE;
            endcase
        end
    end

    always @(posedge clk)
        if (rst) y_valid <= 1'b0;
        else     y_valid <= (state == UPD);

    always @(*) begin
        ld_s     = 1'b0;
        ld_y     = 1'b0;
        ld_x     = 1'b0;
        ld_acc   = 1'b0;
        clr_acc  = 1'b0;
        sel_mul  = 2'd0;
        sel_op   = 1'b0;
        sel_coef = 2'd0;
        sel_add  = 1'b0;

        case (state)
            IDLE: begin
                clr_acc = 1'b1;
                ld_x    = sample_en;
            end
            // B0 * d
            OP1: begin 
                sel_mul = 2'd0;  sel_coef = 2'd0;
                sel_add = 1'b0;  sel_op   = 1'b0;
                ld_acc  = 1'b1;
            end
            // - A1 * y1
            OP2: begin
                sel_mul = 2'd1;  sel_coef = 2'd1;
                sel_add = 1'b0;  sel_op   = 1'b1;
                ld_acc  = 1'b1;
            end
            // - A2 * y2
            OP3: begin
                sel_mul = 2'd2;  sel_coef = 2'd2;
                sel_add = 1'b0;  sel_op   = 1'b1;
                ld_acc  = 1'b1;
            end
            // + 32
            RND: begin
                sel_add = 1'b1;  sel_op   = 1'b0;
                ld_acc  = 1'b1;
            end
            UPD: begin
                ld_s = 1'b1;
                ld_y = 1'b1;
            end
            default: ;
        endcase
    end

endmodule