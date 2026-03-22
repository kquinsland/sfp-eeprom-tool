# Theory of Operation

At a high level, the python script performs the following steps to interact with the EEPROM:

1. Probe 0x50
2. Read 0x00-0x7F  -> save as lower_page_00.bin
3. Write 0x7F = 0x00
4. Read 0x80-0xFF  -> save as upper_page_00.bin

5. Write password to 0x7B-0x7E
6. Write 0x7F = 0x02
7. Read 0x80-0xFF  -> compare with pre-unlock / confirm access

8. For each bank (if supported):
      select bank
      For each page in walk set:
          write 0x7F = page
          read 0x80-0xFF
          save as bank_{bb}_page_{pp}.bin

9. Re-read selected pages for verification

## Manual Interaction

Here's what the looks like using `i2cdetect` and `i2cdump`:

```shell
# By default, the CP2112 will use HID-RAW commands.
# Life gets a lot easier when it's loaded up as a regular i2c device
❯ sudo modprobe i2c-dev

# Confirm that we have the device; your results may vary
❯ i2cdetect -l
i2c-0   smbus           SMBus PIIX4 adapter port 0 at 0b00      SMBus adapter
# <...>
i2c-12  i2c             CP2112 SMBus Bridge on hidraw9          I2C adapter
```

In my case, the `/dev/i2c-12` device corresponds to the CP2112, so we can use that to interact with the SFP EEPROM:

```shell=
❯ sudo i2cdump -y 12 0x50
No size specified (using byte-data access)
    0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f    0123456789abcdef
00: 03 04 07 10 00 00 00 00 00 00 00 06 67 00 00 00    ????…….?g…
10: 08 03 00 1e 46 49 4e 49 53 41 52 20 43 4f 52 50    ??.?FINISAR CORP
20: 2e 20 20 20 00 00 90 65 46 54 4c 58 38 35 37 31    .   ..?eFTLX8571
30: 44 33 42 43 4c 20 20 20 41 20 20 20 03 52 00 48    D3BCL   A   ?R.H
40: 00 1a 00 00 41 52 47 32 41 43 54 20 20 20 20 20    .?..ARG2ACT      
50: 20 20 20 20 31 34 30 34 31 38 20 20 68 f0 03 eb        140418  h???
60: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
70: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
80: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
90: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
a0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
b0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
c0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
d0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
e0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
f0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
```

And reading from the second page:

```shell
❯ sudo i2cdump -y 12 0x51
No size specified (using byte-data access)
    0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f    0123456789abcdef
00: 4e 00 f3 00 49 00 f8 00 90 88 71 48 8c a0 75 30    N.?.I.?.??qH??u0
10: 19 c8 07 d0 18 9c 09 c4 27 10 09 d0 1f 07 0c 5a    ????????'??????Z
20: 27 10 00 64 1f 07 00 9e 00 00 00 00 00 00 00 00    '?.d??.?……..
30: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
40: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00    ….??……?…
50: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b    ?…?…?……?
60: 19 51 7f 59 0e b2 17 75 00 05 00 00 00 00 00 00    ?Q?Y???u.?……
70: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 01    .@…@………?
80: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
90: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
a0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
b0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
c0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
d0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
e0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
f0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    …………….
```

And to 'unlock' the module (assuming a password of `0000`):

```shell
❯ sudo i2ctransfer -y 12 w5@0x50 0x7b 0x00 0x00 0x00 0x00
```

And then to re-dump:

```shell
for addr in 0x50 0x51; do
  outfile="${addr}.bin"
  : > "$outfile"
  for off in $(seq 0 16 240); do
    sudo i2ctransfer -b -y 12 w1@$addr $(printf '0x%02x' "$off") r16 >> "$outfile"
  done
done
```
