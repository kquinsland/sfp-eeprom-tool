# Basic enclosure for the SFP breakout PCB

Meant for the "ichib" SFP breakout board that I used for this project.
It's the black thing with the words "SFP Programmer" on it in this photo:

![SFP Sniff tool in my reader](../docs/_files/sfp09.webp)

Made up of two parts that should be printed like so:

![print orientation](print-orientation.webp)

If you have MMU capabilities, the `1x_lid.embossed.step` file has letters:

![embossed lid](embossed-version.webp)

Any material will do. I had PETG already loaded so that's what I used.

Speeds and nozzle and layer height are up to you and your printer. This was done quickly with a .4mm nozzle and 0.25mm layer height so the details aren't super crisp but it gets the job done.

I didn't have time to design in a proper clip/latch so the lid just sits on top of the base.
Use a few drops of your favorite glue to keep it together if you want.

## Parts

- `1x_lid.step` - The lid of the enclosure.
- `1x.shell.step` - The base of the enclosure that the PCBs will sit in.
- `everything.step` - Both parts as well as the PCBs

If you're going to DIY, you might find these useful:

- `CAD/components/CP2112.step`
- `CAD/components/ICHB-X2-SFP+.step`
