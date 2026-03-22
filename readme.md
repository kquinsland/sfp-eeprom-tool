# SFP EEPROM Tool

A small collection of tools for reading/writing SFP EEPROMs.
Meant to work with / better understand [reverse engineering efforts around the Unifi SFP Wizard](https://github.com/vitaminmoo/sfpw-tool).

Essentially, the questions to answer:

- [ ] What - if anything - is the difference between the EEPROM contents read "directly" vs. via the SFP Wizard?
  - [ ] What about the supposed magic `1.0.5` firmware that can write to modules that other FW versions can't?
- [ ] Can I add better password guess/check/brute-force support than what the SFP Wizard provides?

The way to answer those questions is to read the EEPROM contents directly, and then compare that to what the SFP Wizard reads.

To do that, I've created a super simple version of the "SFP Coder" tools that you can see on Ali Express and the like.
I also have a relatively cheap way to "sniff" the I2C traffic between the SFP Module and the reade to really get an idea of what's going on.

## The Hardware

![SFP Sniff tool in my reader](docs/_files/sfp09.webp)

See the dedicated [`docs/reader.md`](./docs/reader.md) for the hardware details and some notes on the `sfp.py` tool that was written to interact with the reader.`

## The results

I spent way too much time trying to get [`sigrok`](https://sigrok.org/wiki/Main_Page)/pulse-view to work with my knockoff Saleae Logic analyzer but I was never able to get actual measurements to show up.
No issues seeing the device ... but every rail was always `0`, even when I was sure there was activity on the bus.

With the little time I had left, I was able to get [Saleae Logic 2](https://www.saleae.com/downloads) working.
It - apparently - has no tooling for comparing different captures ... which is really unfortunate because "quickly look for big visual differences" is about all the time I have to spend on this project.

In any case, I didn't seen anything super different between what my `sfp.py` was doing versus what the Unifi device was doing.
A copy of the files can be found in the `docs/_files/logic` directory as well/
I also exported each session as "raw" `CSV` files and `.log` files which are just textual representation of the "read/acknowledge" signals on the I2C bus.

Briefly:

- `sfp_py-read-FTLX8571D3BCL-no-unlock-attempt`: My tool, reading the module without trying to unlock it first.
- `sfp_py-read-FTLX8571D3BCL-with-unlock-attempt`: Same, but with an unlock attempt first .
- `ubnt-read-FTLX8571D3BCL`: The Unifi SFP Wizard reading the module.
- `ubnt-write-FTLX8571D3BCL-fail`: The Unifi SFP Wizard attempting to write to the module, but failing. This was done with the `1.1.3` firmware.
- `ubnt-write-FTLX8571D3BCL-1.0.5`: I downgraded to the `1.0.5` firmware and the module claimed it was successful at writing but the trace/log file really show that it was [silently failing to write to the module](https://github.com/vitaminmoo/sfpw-tool/blob/main/doc/HOW_TO_DOWNGRADE_AND_WHY_NOT_TO.md).

You can see some additional comparison work in the [`comparison.md`](docs/comparison.md) but it's worth noting that I didn't have a way to sniff the i2c bus at the time I did that work.

## Prior work / resources used

- [GitHub - vitaminmoo/sfpw-tool: Fully Featured CLI/TUI for SFP Wizard · GitHub](https://github.com/vitaminmoo/sfpw-tool)
- [`https://www.hitoha.moe/read-sfp-i2c-via-ch341a-programmer`](https://www.hitoha.moe/read-sfp-i2c-via-ch341a-programmer)
- [GitHub - hfuller/transceiver-notes: Notes about hacking, programming, and otherwise dinking with SFPs and other optical transceivers. · GitHub](https://github.com/hfuller/transceiver-notes)
- [GitHub - palmtop/SFP-reprogrammer · GitHub](https://github.com/palmtop/SFP-reprogrammer)
- [sfppi/sfppi-vendor.c at master · sonicepk/sfppi · GitHub](https://github.com/sonicepk/sfppi/blob/master/sfppi-vendor.c)
