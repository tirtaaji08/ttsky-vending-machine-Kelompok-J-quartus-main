# SPDX-FileCopyrightText: © 2026 Kelompok J - Teknik Elektro UNDIP
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, FallingEdge


def pack_in(coin=0, v5=0, v10=0, bt=0, bk=0):
    """Pack ui_in = {3'b0, btn_kopi, btn_teh, valid10, valid5, coin_in}."""
    return (bk << 4) | (bt << 3) | (v10 << 2) | (v5 << 1) | coin


def read_u8(sig):
    """Read 8-bit signal with X/Z check (Cocotb 1.x & 2.x compatible)."""
    raw = str(sig.value).lower()
    assert "x" not in raw and "z" not in raw, f"Signal contains X/Z: {raw}"
    return int(sig.value)


@cocotb.test()
async def test_vending_machine_quartus(dut):
    dut._log.info("Start Vending Machine Moore FSM verification (Quartus Baseline, RTL & GL)")

    try:
        clock = Clock(dut.clk, 100, unit="ns")
    except TypeError:
        clock = Clock(dut.clk, 100, units="ns")
    cocotb.start_soon(clock.start())

    # Initial async reset (rst_n=0, ena=1, ui_in=0, uio_in=0)
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)

    # Release reset on falling edge for 50 ns setup/hold margin (GL_TEST safe)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)

    def check_outputs(exp_state, exp_out, desc):
        uo_val = read_u8(dut.uo_out)
        uio_val = read_u8(dut.uio_out)
        oe_val = read_u8(dut.uio_oe)
        assert (uo_val >> 5) == 0, f"[{desc}] uo_out[7:5] nonzero: {uo_val:08b}"
        assert (uio_val >> 3) == 0, f"[{desc}] uio_out[7:3] nonzero: {uio_val:08b}"
        assert oe_val == 0x07, f"[{desc}] uio_oe mismatch: got 0x{oe_val:02x}, exp 0x07"
        assert (uo_val & 0x1F) == exp_out, (
            f"[{desc}] uo_out[4:0] mismatch: got {uo_val & 0x1F:05b}, exp {exp_out:05b}"
        )
        assert (uio_val & 0x07) == exp_state, (
            f"[{desc}] state mismatch: got {uio_val & 0x07:03b}, exp {exp_state:03b}"
        )

    async def step(coin=0, v5=0, v10=0, bt=0, bk=0, ena=1, exp_state=0, exp_out=0, desc=""):
        dut.ena.value = ena
        dut.ui_in.value = pack_in(coin, v5, v10, bt, bk)
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
        check_outputs(exp_state, exp_out, desc)

    # Reset state check
    check_outputs(0b000, 0b00000, "Post-reset S0")

    # ena=0 hold test: coin_in=1 while ena=0 must keep state at S0
    await step(coin=1, ena=0, exp_state=0b000, exp_out=0b00000, desc="ena=0 hold in S0")
    await step(coin=0, ena=1, exp_state=0b000, exp_out=0b00000, desc="S0 idle self-loop")

    # Scenario 1: Rp5.000 -> self-loop -> Kopi (S4, M4=1) -> S0
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1 coin_in")
    await step(v5=1,   exp_state=0b010, exp_out=0b01000, desc="S1->S2_5 valid5")
    await step(        exp_state=0b010, exp_out=0b01000, desc="S2_5 self-loop")
    await step(bk=1,   exp_state=0b101, exp_out=0b00010, desc="S2_5->S4 btn_kopi")
    await step(        exp_state=0b000, exp_out=0b00000, desc="S4->S0 auto")

    # Scenario 2: Rp10.000 -> self-loop -> Teh (S3, M3=1) -> S0
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1 coin_in")
    await step(v10=1,  exp_state=0b011, exp_out=0b01000, desc="S1->S2_10 valid10")
    await step(        exp_state=0b011, exp_out=0b01000, desc="S2_10 self-loop")
    await step(bt=1,   exp_state=0b100, exp_out=0b00100, desc="S2_10->S3 btn_teh")
    await step(        exp_state=0b000, exp_out=0b00000, desc="S3->S0 auto")

    # Scenario 3: Rp5.000 -> wrong Teh -> Refund (S5) -> S0
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(v5=1,   exp_state=0b010, exp_out=0b01000, desc="S1->S2_5")
    await step(bt=1,   exp_state=0b110, exp_out=0b00001, desc="S2_5->S5 wrong btn_teh")
    await step(        exp_state=0b000, exp_out=0b00000, desc="S5->S0 auto")

    # Scenario 4: Rp10.000 -> wrong Kopi -> Refund (S5) -> S0
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(v10=1,  exp_state=0b011, exp_out=0b01000, desc="S1->S2_10")
    await step(bk=1,   exp_state=0b110, exp_out=0b00001, desc="S2_10->S5 wrong btn_kopi")
    await step(        exp_state=0b000, exp_out=0b00000, desc="S5->S0 auto")

    # Scenario 5: Invalid nominal (valid5=0, valid10=0) -> Refund (S5) -> S0
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(        exp_state=0b110, exp_out=0b00001, desc="S1->S5 invalid (0,0)")
    await step(        exp_state=0b000, exp_out=0b00000, desc="S5->S0 auto")

    # Priority (1,1) edge cases matching baseline RTL:
    # S1 (valid5=1, valid10=1) -> S2_5; S2_5 (btn_teh=1, btn_kopi=1) -> S4
    await step(coin=1,      exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(v5=1, v10=1, exp_state=0b010, exp_out=0b01000, desc="S1 (1,1)->S2_5 priority")
    await step(bt=1, bk=1,  exp_state=0b101, exp_out=0b00010, desc="S2_5 (1,1)->S4 priority")
    await step(             exp_state=0b000, exp_out=0b00000, desc="S4->S0 auto")

    # S2_10 (btn_teh=1, btn_kopi=1) -> S3
    await step(coin=1,     exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(v10=1,      exp_state=0b011, exp_out=0b01000, desc="S1->S2_10")
    await step(bt=1, bk=1, exp_state=0b100, exp_out=0b00100, desc="S2_10 (1,1)->S3 priority")
    await step(            exp_state=0b000, exp_out=0b00000, desc="S3->S0 auto")

    # Async reset mid-transaction (S2_10 -> rst_n=0 -> S0)
    await step(coin=1, exp_state=0b001, exp_out=0b10000, desc="S0->S1")
    await step(v10=1,  exp_state=0b011, exp_out=0b01000, desc="S1->S2_10")
    dut.ui_in.value = 0
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    check_outputs(0b000, 0b00000, "Async reset mid-transaction")
    dut.rst_n.value = 1

    dut._log.info("ALL QUARTUS BASELINE VERIFICATION SCENARIOS PASSED!")
