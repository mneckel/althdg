# althdg
Project for Altitude and Heading. Instant on when you power on the vehicle, gets a fix in a couple seconds. No transmit, no WiFi. This uses a single standalone script (main.py) in the RaspberryPi Pico. In the tzone/ folder is different application, no need for them.


# GNSS Nav Display

A display like this:  
**HDG:122**           
**4882ft**  
<sub>55.0 mph</sub>  
<sub>Lat DD mm.mmmN</sub>  
<sub>Lon DD mm.mmmW</sub>  

# Hardware

## Raspberry Pi Pico 2

Must buy the one with the headers soldered on. The paraoid should buy the one with no WiFi or BTLE as well.

* [Home page for RaspberryPi Pico 2](https://www.raspberrypi.com/products/raspberry-pi-pico-2/)  
* [https\://www\.amazon.com/dp/B0DG3QPQCT](https://www.amazon.com/dp/B0DG3QPQCT)

## GNSS Module

RYS352A \+3.3V UART interface GPS GLONASS Galileo BeiDou GNSS antenna module  
[https\://reyax.com/product/GPS-GNSS/RYS352A](https://reyax.com/product/GPS-GNSS/RYS352A)

The REYAX RYS352A datasheet specifies a 6-pin Molex 53261-0671 connector with \+3.3V logic (default UART baud rate: 115200 bps):  
• Pin 1 — 1PPS (Output): One-pulse-per-second timing output.  
• Pin 2 — GND (Ground): System ground reference.  
• Pin 3 — TXD (Output): UART serial transmit data (connect to your microcontroller or USB-to-UART adapter's RX pin).  
• Pin 4 — RXD (Input): UART serial receive data (connect to your microcontroller or USB-to-UART adapter's TX pin).  
• Pin 5 — VCC (Input): Power supply and I/O voltage (+2.5V to \+3.63V, typically 3.3V).  
• Pin 6 — RESET\_N (Input): Active-low reset; pull low for at least 100 ms to reset the module.

**Wiring notes:**  
• Keep logic and supply voltage strictly within 2.5V–3.63V; do not feed 5V directly into VCC or RXD without level shifting.  
• Units with through-hole pin headers mirror pins 1–6 alongside additional ground pins for PCB mounting.

## LCD
**waveshare 1.8inch LCD Display** Module for Raspberry Pi Pico Microcontroller Board,160×128 Resolution 65K RGB Colors Display TFT Screen,SPI Interface  
[https\://www\.waveshare.com/pico-lcd-1.8.htm](https://www.waveshare.com/pico-lcd-1.8.htm)

160×128 resolution, 65K RGB colors, clear and colorful displaying effect  
SPI interface, requires minimal IO pins  
Comes with development resources and manual (Raspberry Pi Pico C/C++ and MicroPython examples)

Product Dimensions	2.05 x 1.1 x 1.36 inches  
Item Weight	0.88 ounces  
Manufacturer	Waveshare  
ASIN	B093L9WVLB  
Item model number	RS3248  
Features  
1.8" LCD Display Module For Pico  
Embedded ST7735S Driver, Using SPI Bus  
Comes with Raspberry Pi Pico C/C++ and MicroPython Demo2.Raspberry Pi Pico Header Compatibility  
Onboard Female Pin Header For Direct Attaching To Raspberry Pi Pico


### **Wiring Reference (Raspberry Pi Pico 2\)**
The entire Pico 2 plugs into the Waveshare 1.8". No need to solder connections from the Pico to the Waveshare 1.8".

| Component | Signal | Pico 2 Pin | Notes |
| :---- | :---- | :---- | :---- |
| **Waveshare 1.8" LCD** | VCC / BL | 3V3(OUT) (Pin 36\) | 3.3V power |
|  | GND | GND | Common ground |
|  | SCK (SCL) | GP10 (Pin 14\) | SPI1 SCK |
|  | SDA (MOSI) | GP11 (Pin 15\) | SPI1 TX |
|  | CS | GP13 (Pin 17\) | Chip select |
|  | DC (A0) | GP14 (Pin 19\) | Data / Command |
|  | RST | GP15 (Pin 20\) | Reset |
| **RYS352A GNSS Module** | VCC | 3V3(OUT) (Pin 36\)| 3.3V power |
|  | GND | GND (Pin 38\) | Common ground |
|  | TX | GP5 (Pin 7\) | UART1 RX (GPS TX $\rightarrow$ Pico RX) |
|  | RX | GP4 (Pin 6\) | UART1 TX (Pico TX $\rightarrow$ GPS RX) |

## User Notes
1. A green LED on the GNSS module will flash when this a fix.
2. The GNSS module module acquires a fix pretty fast. If it doesn't have on in 60 seconds, something is wrong.
