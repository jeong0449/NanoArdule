# Hardware

This document provides a minimal overview of the Nano Ardule hardware.
Only the wiring diagram, MIDI schematic, and pin mapping are described here.
For design rationale and firmware behavior, refer to the main [`README`](../README.md).

---

## Wiring Diagram

<img src="../images/Nano_Ardule_Wiring_Diagram.svg" width="600" alt="Nano Ardule Wiring Diagram">

---

## MIDI Interface Schematic

<img src="../images/MIDI_schematics.png"  width="600" alt="MIDI Interface Schematic">


---

## Notes on Special Pins

### UART RX/TX and Jumper Isolation (Connector 4)

Pins **D0 (RX)** and **D1 (TX)** are used for
**MIDI IN** and **MIDI OUT**, respectively.
On the classic Arduino Nano, these pins are shared
with the USB-to-serial interface used for firmware upload.

Connector (4) is a 5-pin jumper header.
The pins are numbered **1 through 5 from left to right**,
as shown in the wiring diagram.

- Pins 1–2: TX (MIDI OUT) jumper
- Pin 3: NC (No Connection)
- Pins 4–5: RX (MIDI IN) jumper

For normal MIDI operation, both jumper pairs (1–2 and 4–5)
must be connected. Pin 3 must remain unconnected.

Before uploading firmware to a classic Arduino Nano,
remove the RX jumper (pins 4–5) to prevent signal
contention between the MIDI IN circuit and the
USB-to-serial interface.
The TX jumper (pins 1–2) may remain connected.

After uploading, reinstall the RX jumper to restore
normal MIDI operation.

This workaround is **not required** when using the
**Arduino Nano Every**, which uses a separate UART
for USB serial communication.
Both jumpers may remain connected during firmware upload.

### A6 (PART SELECT Button)

Pin **A6** is an **analog-input-only pin** and is therefore well suited for use as a button input.

Because A6 does not support the internal pull-up resistor, an **external pull-up resistor is required** when using this pin.

---

## Pin Mapping

| Arduino Pin | MIDI Controller | Drum Pattern Player |
|------------|----------------|---------------------|
| D0 | MIDI IN (RX) | - |
| D1 | MIDI OUT (TX) | - |
| D2 | Rotary Encoder CLK | - |
| D3 | Rotary Encoder DT | - |
| D4 | Encoder SW | - |
| D5 | MULTI Button | INTERNAL Pattern Mode (long press)|
| D6 | STOP / EXIT Button | - |
| D7 | SAVE / + Button | STEP + |
| D8 | LOAD / − Button | STEP − |
| D9 | MIDI Activity LED | - |
| D10 | microSD CS | - |
| D11 | microSD MOSI | - |
| D12 | microSD MISO | - |
| D13 | microSD SCK | - |
| A0 | Part A LED | Status LED |
| A1 | Part B LED | Status LED |
| A2 | Drums LED | Mode / Activity LED |
| A3 | PLAY / PAUSE Button | - |
| A4 | LCD SDA | - |
| A5 | LCD SCL | - |
| A6 | PART SELECT Button | Genre / Sort / Function (long press)|

---

## Nano Ardule Hardware Prototype

<img src="../images/Nano_Ardule.png"  width="600" alt="Nano Ardule prototype enclosed in a plastic case">

---

## Post-PC900 MIDI IN (6N138 Replacement Circuit)

The original design used the **Sharp PC900 opto-isolator**, which was commonly found in early MIDI interfaces.  
Unfortunately the PC900 has become increasingly difficult to source. For new builds we recommend using the widely available **6N138 optocoupler** instead.
For reference, see the SparkFun MIDI Shield schematic using the 6N138 optocoupler:

https://cdn.sparkfun.com/datasheets/Dev/Arduino/Shields/Midi_Shieldv15.pdf

However, the 6N138 **is not a drop-in replacement** for the PC900.

Unlike the PC900, the 6N138 uses a **photodarlington output stage** which produces slower signal edges.  
To ensure reliable UART reception at the MIDI baud rate (31,250 bps), an additional **Schmitt trigger buffer** should be used.

In this design the spare gates of a **74HC14** are used to clean up the signal.

### Base resistor on pin 7

When using the **6N138**, it is strongly recommended to connect **pin 7 (base of the output transistor)** to **GND through a resistor**, typically around **10 kΩ**.

This resistor significantly improves switching performance.

Because the 6N138 uses a **photodarlington transistor**, charge tends to accumulate in the base region while the device is conducting.  
Without a discharge path, this stored charge causes the transistor to turn off slowly, resulting in **long fall times and distorted signal edges**.

The resistor on pin 7 provides a **discharge path for the base**, allowing the transistor to turn off more quickly.  
This reduces storage time and produces much cleaner digital transitions.

In short, the resistor:

- prevents charge storage in the photodarlington base  
- improves turn-off speed  
- produces sharper signal edges  
- improves reliability of MIDI UART reception  

### Recommended signal chain

````
MIDI IN → 6N138 → pull-up resistor (4.7 kΩ – 10 kΩ) → 74HC14 → 74HC14 → MCU RX
````
A value around **4.7 kΩ** is commonly recommended because it produces faster rising edges.


Using **two cascaded Schmitt trigger gates** is recommended:

* First gate sharpens the slow edge from the optocoupler
* Second gate restores polarity and further cleans the signal

This produces a very stable logic-level waveform for the microcontroller UART.

### Practical advantages of this design

Compared with a direct optocoupler output, this circuit provides:

- reliable operation at **31,250 bps MIDI speed**
- excellent noise immunity
- compatibility with **modern microcontrollers**
- improved timing stability

Using the **6N138 + 74HC14 combination** has become a widely adopted solution for modern MIDI hardware designs where the original PC900 is no longer available.

### Why not use the 6N137?

Another optocoupler frequently mentioned in MIDI designs is the **6N137**.  
At first glance it may seem like a better choice because it is a **much faster device** than the 6N138.

However, the 6N137 is **not always the most suitable optocoupler for MIDI input circuits**.

The reason is related to the way MIDI signals are transmitted.

MIDI uses a **5 mA current loop** through the LED of the optocoupler.  
The 6N137 requires a relatively **higher LED drive current** to switch reliably compared with the 6N138.

Because of this, some MIDI devices may not provide enough current to reliably drive a 6N137, especially when:

- the transmitter uses conservative resistor values  
- cable lengths are long  
- the transmitter current is slightly below the nominal 5 mA  

The **6N138**, on the other hand, has a **much higher current transfer ratio (CTR)** due to its photodarlington output stage.  
This allows it to operate reliably even with lower LED current.

For this reason the **6N138 became the most commonly used optocoupler in many MIDI interface designs**, despite being slower.

The slower switching speed can easily be compensated for by adding a **Schmitt trigger buffer**, such as the **74HC14**, which produces clean digital edges for the microcontroller UART.

In summary:

| Device | Advantages | Disadvantages |
|------|------|------|
| **6N138** | High CTR, works reliably with low LED current | Slower edges (needs Schmitt trigger cleanup) |
| **6N137** | Very fast logic output | Requires higher LED current |

For robust MIDI hardware designs, the **6N138 + Schmitt trigger buffer** remains a very reliable solution.

