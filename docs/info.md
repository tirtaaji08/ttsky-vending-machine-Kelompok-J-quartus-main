<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project implements a 3-bit Moore Finite State Machine (FSM) controller for a beverage vending machine developed by Kelompok J (Departemen Teknik Elektro, Universitas Diponegoro) as the Quartus Cyclone IV E baseline targeted to a Tiny Tapeout SKY130A 1x1 tile.

The FSM uses asynchronous active-low reset (`rst_n`) and synchronous enable gating (`ena`): state transitions occur on the rising edge of `clk` only when `ena = 1`.

### State Encoding and Outputs

| State | `Q[2:0]` (`uio_out[2:0]`) | Description | `uo_out[4:0]` (`baca_aktif, tombol_aktif, M3_teh, M4_kopi, refund`) |
| :--- | :---: | :--- | :---: |
| `S0` | `3'b000` | Idle | `5'b00000` |
| `S1` | `3'b001` | Coin / bill sensor read | `5'b10000` |
| `S2_5` | `3'b010` | Balance Rp5.000 (coffee eligible) | `5'b01000` |
| `S2_10` | `3'b011` | Balance Rp10.000 (tea eligible) | `5'b01000` |
| `S3` | `3'b100` | Dispense tea (`M3_teh`) | `5'b00100` |
| `S4` | `3'b101` | Dispense coffee (`M4_kopi`) | `5'b00010` |
| `S5` | `3'b110` | Refund (`refund`) | `5'b00001` |

- `uo_out[4:0]` drives the five one-hot Moore actuator/status outputs (`uo_out[7:5]` tied to `3'b000`).
- `uio_out[2:0]` exposes the current 3-bit state (`Q2..Q0`) for observation/debug, with `uio_oe = 8'b0000_0111` (`uio[2:0]` configured as outputs, `uio[7:3]` as inputs with `uio_out[7:3] = 5'b0`).
- Completion states (`S3`, `S4`, `S5`) return automatically to `S0` on the next enabled clock edge.

## How to test

1. Drive `ena = 1`, `ui_in = 8'h00`, `uio_in = 8'h00`, and assert `rst_n = 0` for several clock cycles, then release `rst_n = 1`. Confirm `uo_out == 8'h00`, `uio_out == 8'h00`, and `uio_oe == 8'h07`.
2. **Coffee flow (Rp5.000):** Pulse `ui_in[0]` (`coin_in = 1`) to enter `S1` (`uo_out = 8'h10`), then assert `ui_in[1]` (`valid5 = 1`) to enter `S2_5` (`uo_out = 8'h08`, `uio_out = 8'h02`), then assert `ui_in[4]` (`btn_kopi = 1`) to enter `S4` (`uo_out = 8'h02`, `uio_out = 8'h05`). On the next clock cycle, the FSM returns to `S0`.
3. **Tea flow (Rp10.000):** Pulse `coin_in = 1` -> `valid10 = 1` (`ui_in[2]`) -> `S2_10` (`uio_out = 8'h03`) -> `btn_teh = 1` (`ui_in[3]`) -> `S3` (`uo_out = 8'h04`, `uio_out = 8'h04`) -> `S0`.
4. **Refund flows:** From `S1` with `valid5 = 0, valid10 = 0`, or from `S2_5` with `btn_teh = 1`, or from `S2_10` with `btn_kopi = 1`, the FSM transitions to `S5` (`uo_out = 8'h01`, `uio_out = 8'h06`) and then returns to `S0`.
5. **Enable & async reset:** Holding `ena = 0` freezes state transitions; asserting `rst_n = 0` mid-transaction immediately resets the FSM to `S0`.

## External hardware

No specialized external hardware is required. Standard switches or buttons can drive `ui_in[4:0]`, and LEDs or a logic analyzer can monitor `uo_out[4:0]` and `uio_out[2:0]`.
