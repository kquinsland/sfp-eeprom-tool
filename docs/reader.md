# My super budget SFP EEPROM reader/writer project

Ultimately, the EEPROM is just an i2c device.

The only things that's even remotely 'exotic' is the SFP module socket itself.
And it turns out that they [are not hard to find/buy](https://www.aliexpress.us/item/2251832872593570.html).
The downside to this approach is that I'd have to design a footprint and a small PCB to hold the socket. That's an hour or two of work plus a week for the PCBs to come back and to top it all off, there's trump's ~~Tariffs~~ taxes which would eliminate any cost savings.

With a bit more browsing, I think I found the two cheapest "ready to go" options for this project:

- It looks like the company going by the name of [ichib](http://www.ichib.com/) has a modular programmer device where the main PCB that interfaces with the computer can host "adapter" boards to accommodate SFP / QSFP ... etc modules. I ordered [their SFP adapter](https://www.aliexpress.us/item/3256809384179036.html) and mapped out the pins below.
- It wasn't until after had ordered and received the above device did I find this [this](https://www.aliexpress.us/item/3256808946985471.html).
  - As it turns out, that's PERFECT for this project and I would go for this option, first, if I had to do it again.

Regardless of how you're interfacing with the SFP module, you need _something_ that can speak i2c to the module.

The cheapest option is a simple [CP2112 based USB to i2c adapter](https://www.aliexpress.us/item/3256809999178398.html).

## ichib pinout

There was no indicated `pin1` marker so I chose the lower left corner as the starting point and numbered the pins this way:

![sfp module numbered pins](_files/sfp07.webp)

I don't know if it was intentional or not, but my device didn't have the cage soldered on so it was trivial to beep out the pins.
The pinout is as follows:

| SFP pin | name/purpose  | ichib PIN |
| ------- | ------------- | --------- |
| 1       | VeeT  / GND   | 1,3,5     |
| 4       | SDA           | 8         |
| 5       | SCL           | 7         |
| 15      | VccR / rx vcc | 2         |
| 16      | VccT / tx vcc | 2         |

I didn't look too closely at what `SW2` is for, but I'd bet it's the `TX/RX` enable switch.

## Wiring

It looks like this:

![completed wiring](_files/sfp04.webp)

![USB/i2c wiring closeup](_files/sfp05.webp)

![sfp module wiring closeup](_files/sfp06.webp)

And just for giggles, here's a few photos of the ichib module pcb.

![sfp module underside](_files/sfp01.webp)

![sfp module topside](_files/sfp02.webp)

![sfp module topside with no cage](_files/sfp03.webp)

## Enclosure

There is a hastily designed / printed enclosure for the reader that I threw together in an hour.
Details [on that are here](../CAD/readme.md).

## The i2c sniffer

There's no markings - whatsoever - on this device so I can't really 'brand' it.

It looks like this

![sfp module topside with no cage](_files/sfp10.webp)

![sfp module topside with no cage](_files/sfp11.webp)

Fortunately, the PCB is silk-screened so no guesses / table / annotated photos needed to know which pins are which :).

## SFP Pins

| Pin# | Name       | Logic     | Description                                             |
| ---- | ---------- | --------- | ------------------------------------------------------- |
| 1    | VeeT       |           | Module Transmitter Ground                               |
| 2    | Tx_Fault   | LVTTL-O   | Module Transmitter Fault                                |
| 3    | Tx_Disable | LVTTL-I   | Transmitter Disable, Turns off transmitter laser output |
| 4    | SDA        | LVTTL-I/O | 2 Wire Serial Interface Data Line                       |
| 5    | SCL        | LVTTL-I/O | 2 Wire Serial Interface Data Line                       |
| 6    | MOD_ABS    |           | Module Absent, connected to VeeT or VeeR in the module  |
| 7    | RS0        | LVTTL-I   | Rate Select 0 (not functional for 10GE type)            |
| 8    | RX_LOS     | LVTTL-O   | Receiver Loss of Signal Indication                      |
| 9    | RS1        | LVTTL-I   | Rate Select 1 (not functional for 10GE type)            |
| 10   | VeeR       |           | Module Receiver Ground                                  |
| 11   | VeeR       |           | Module Receiver Ground                                  |
| 12   | RD-        | CML-O     | Receiver Inverted Data Output                           |
| 13   | RD+        | CML-O     | Receiver Non-Inverted Data Output                       |
| 14   | VeeR       |           | Module Receiver Ground                                  |
| 15   | VccR       |           | Module Receiver 3.3V Supply                             |
| 16   | VccT       |           | Module Transmitter 3.3V Supply                          |
| 17   | VeeT       |           | Module Transmitter Ground                               |
| 18   | TD+        | CML-I     | Transmitter Non-Inverted Data Input                     |
| 19   | TD-        | CML-I     | Transmitter Inverted Data Input                         |
| 20   | VeeT       |           | Module Transmitter Ground                               |
