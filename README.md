# FT2232H Breakout Board with Level Shifting

![Assembled Board](assembled.jpg)

This is a custom-designed FT2232H breakout board featuring onboard logic level shifting and selectable target voltage support (1.8V, 2.5V, 3.3V, and 5V). It also includes a dedicated hardware switch to easily isolate the chip clip from the target device without needing to physically disconnect it. Two sets of 4.7k Ohm pull up resistors to the variable voltage rail are available for I2C on both channels, toggleable via DIP switch.

## Hardware Design

### Schematic
![Schematic](Schematic.png)

### PCB Layout
![PCB Layout](PCB.png)

## Bill of Materials (BOM)

### Integrated Circuits (ICs)

| Reference | Qty | Value | Footprint | Datasheet |
| :--- | :---: | :--- | :--- | :--- |
| **U1** | 1 | LDK130M18R | `Package_TO_SOT_SMD:SOT-23-5` | [Datasheet](http://www.st.com/content/ccc/resource/technical/document/datasheet/29/10/f7/87/2f/66/47/f4/DM00076097.pdf/files/DM00076097.pdf/jcr:content/translations/en.DM00076097.pdf) |
| **U2** | 1 | LDK130M25R | `Package_TO_SOT_SMD:SOT-23-5` | [Datasheet](http://www.st.com/content/ccc/resource/technical/document/datasheet/29/10/f7/87/2f/66/47/f4/DM00076097.pdf/files/DM00076097.pdf/jcr:content/translations/en.DM00076097.pdf) |
| **U3** | 1 | AP2112K-3.3 | `Package_TO_SOT_SMD:SOT-23-5` | [Datasheet](https://www.diodes.com/assets/Datasheets/AP2112.pdf) |
| **U4** | 1 | USBLC6-2SC6 | `Package_TO_SOT_SMD:SOT-23-6` | [Datasheet](https://www.lcsc.com/datasheet/C2827654.pdf?spm=wm.sxq.inf.ggs___wm.fly.bg.1.xh&lcsc_vid=TlZWX10FEgNWUFVTR1NYBgJRTgRcUgJVEgVdU1RTRlAxVlNeRlldVVVUT1ZeXzsOAxUeFF5JWBYZEEoKFBINSQcJGk4NBhADEA4cHktRR1NADxALGw%3D%3D) |
| **U5** | 1 | FT2232HL | `Package_QFP:LQFP-64_10x10mm_P0.5mm` | [Datasheet](https://www.ftdichip.com/Support/Documents/DataSheets/ICs/DS_FT2232H.pdf) |
| **U6, U7** | 2 | SN74LVC8T245PWR | `Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm` | [Datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc8t245.pdf) |
| **U8** | 1 | 93LCxxBxxOT | `Package_TO_SOT_SMD:SOT-23-6` | [Datasheet](http://ww1.microchip.com/downloads/en/DeviceDoc/20001749K.pdf) |

### Connectors & Interfaces

| Reference | Qty | Value | Footprint | Datasheet |
| :--- | :---: | :--- | :--- | :--- |
| **J1** | 1 | USB_C_Receptacle_USB2.0_14P | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` | [Datasheet](https://www.usb.org/sites/default/files/documents/usb_type-c.zip) |
| **J2** | 1 | Power | `Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical` | - |
| **J3** | 1 | AOUT | `Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical` | - |
| **J4** | 1 | BOUT | `Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical` | - |
| **J5** | 1 | LSIN | `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical` | - |
| **J6** | 1 | LSOUT | `Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical` | - |

### Switches & Buttons

| Reference | Qty | Value | Footprint | Datasheet |
| :--- | :---: | :--- | :--- | :--- |
| **SW1** | 1 | SW_DIP_x04 | `Button_Switch_SMD:SW_DIP_SPSTx04_Slide_Copal_CHS-04A_W5.08mm_P1.27mm_JPin` | - |
| **SW2** | 1 | CAS-D20TA | `parts:SW_CAS-D20TA` | - |
| **SW3** | 1 | SW_Nidec_CAS-120A1 | `Button_Switch_SMD:Nidec_Copal_CAS-120A` | [Datasheet](https://www.nidec-components.com/e/catalog/switch/cas.pdf) |
| **SW4** | 1 | Reset Button | `Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2` | - |
| **SW5, SW6** | 2 | SW_DIP_x03 | `Button_Switch_SMD:SW_DIP_SPSTx03_Slide_KingTek_DSHP03TJ_W5.25mm_P1.27mm_JPin` | - |

### Passive Components

#### Capacitors

| Reference | Qty | Value | Footprint |
| :--- | :---: | :--- | :--- |
| **C1-C6** | 6 | 1 µF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |
| **C7, C32** | 2 | 10 nF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |
| **C8, C10-C13, C16, C18-C20, C23, C26-C29, C31** | 15 | 100 nF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |
| **C9** | 1 | 2.2 nF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |
| **C14, C15** | 2 | 10 pF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |
| **C17, C21-C25, C30, C33** | 7 | 4.7 µF | `Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder` |

#### Resistors
| Reference | Qty | Value | Footprint |
| :--- | :---: | :--- | :--- |
| **R1** | 1 | 2.2 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R2, R3** | 2 | 5.1 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R4** | 1 | 12 kΩ (1%) | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R5** | 1 | 1 MΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R6-R8** | 3 | 10 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R9** | 1 | 2 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R10** | 1 | 1 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |
| **R11-R14** | 4 | 4.7 kΩ | `Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder` |

#### Inductors / Ferrite Beads
| Reference | Qty | Value | Footprint |
| :--- | :---: | :--- | :--- |
| **L1, L2, L3** | 3 | 600 Ω / 0.5 A | `Inductor_SMD:L_0603_1608Metric_Pad1.05x0.95mm_HandSolder` |

### Crystals & Diodes

| Reference | Qty | Value | Footprint | 
| :--- | :---: | :--- | :--- |
| **Y1** | 1 | Crystal_GND24 | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm_HandSoldering` |
| **D1** | 1 | RED LED | `LED_SMD:LED_0603_1608Metric` |
