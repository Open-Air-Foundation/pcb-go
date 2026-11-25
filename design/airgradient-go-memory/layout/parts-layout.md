# Per-part layout checklist (draft from pcb_inventory.py)

Fill every 'From the datasheet' block in phase 2 with page citations. A line the datasheet does not cover says so; it is never left blank.

Inventory: 2 capacitor, 1 connector, 1 ic, 3 resistor

Area: courtyards sum to 307 mm² (bounding boxes, one side); largest: J1 230 mm², U1 67 mm², R2 2 mm², R1 2 mm², R3 2 mm²

## J1 TF land, castellated — connector (block MEMORY)

- Footprint: `airgradient-go-memory:TF-CARD-XG8P_Land_Castellated`, 10 pads
- Nets: +3.3V, /NAND_CLK, /NAND_CS, /NAND_DI, /NAND_DO
- Parts on its nets: R1

From the datasheet (phase 2, cite pages):

| Topic | Requirement | Page |
|---|---|---|
| Placement | | |
| Routing | | |
| Vias and ground | | |
| Keepout / copper | | |
| Thermal | | |

## U1 W25N512GVEIG — ic (block MEMORY)

- Footprint: `easyeda2kicad-oaf:WSON-8_L8.0-W6.0-P1.27-TL-1`, 9 pads; thermal pad(s) 9
- Supply pins: VCC(8)→+3.3V; ground pins: GND(4), GND(9)
- Decoupling found: C1 0.1uF/16V, C2 1uF/25V
- Nets: +3.3V, /NAND_CLK, /NAND_CS, /NAND_DI, /NAND_DO, /NAND_HOLD, /NAND_WP
- Parts on its nets: R1, R2, R3
- Rules that likely apply: GEN-01, GEN-02, PWR-70

From the datasheet (phase 2, cite pages):

| Topic | Requirement | Page |
|---|---|---|
| Placement | | |
| Routing | | |
| Vias and ground | | |
| Keepout / copper | | |
| Thermal | | |

