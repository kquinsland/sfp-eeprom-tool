The goal here is to implement a python script that can unlock and read the contents of the SFP EEPROM.

Please see `docs/theory.md` for a more detailed writeup of the theory and the steps involved in unlocking the EEPROM.
Use `structlog` and `click` to make the script more user friendly and easier to debug.

The tool should support the following features:

- Discover all addresses on a particular I2C bus and identify which ones are SFP modules.

- Dump the contents of the SFP EEPROM to a file.
  - allow the user to specify if they want to dump one bin file for the entire SFP module or one bin file per device on the i2c bus (e.g. 0x50.bin, 0x51.bin, etc.)
  - Default to one bin file per module with the name defaulting to the SFP module's model number (if it can be derived from the EEPROM contents) or a timestamp if not.
  - Allow the user to set an explicit file name if they want to, use that instead of the default naming scheme.
  - default to `bin-dumps/` in the current working directory if no output directory is specified.
  - allow the user to specify an unlock password, attempt to unlock the device using that password, and dump the contents of the EEPROM if successful. Allow the user to explicitly disable checking to see if successful.
  - allow the user to specify a vendor/model -> password mapping file (default to `passwords/passwords.yaml`) and attempt to unlock the device using the password from the mapping file if the vendor/model can be derived from the EEPROM contents.

- Parse an existing binary file to show the contents of the EEPROM in a human readable format and a machine readable format (json, yaml)

- Allow the user to brute-force the unlock password using a user provided dictionary file (default to `passwords/guesses.yaml`) and dump the contents of the EEPROM if successful.

Usage should look something like this:

```shell
# Set once so the user doesn't have to --device /dev/i2c-1 every time
❯ export SFP_I2C_BUS=/dev/i2c-1


# Scan for SFP modules on the I2C bus
❯ python3 sfp.py scan

# Scan results might show that there is a device at address 0x50 and 0x51
# Set once so the user doesn't have to --base-address 0x50 every time
❯ export SFP_I2C_BASE_ADDRESS=0x50

# If the user doesn't want to specify the --output-dir every time (and the default is unsatisfactory)
❯ export SFP_DUMP_OUTPUT_DIR=/path/to/dumps/

# Dump the contents of the SFP EEPROM to bin files, one per device or per module using the format
#    ${model_number}-{address}.bin or ${timestamp}-${address}.bin
❯ python3 sfp.py dump --per-address

# The --per-module is default; because no --name is specified, the output file will be named after the SFP module's model number or a timestamp if it can't be derived from the EEPROM contents. Use the `passwords/passwords.yaml` mapping file to attempt to unlock the device before dumping the contents of the EEPROM. If the mapping file doesn't contain an entry for this module, skip the unlock attempt and dump the contents of the EEPROM as is.
❯ python3 sfp.py dump

# User wants to dump the contents of the module to a single file in a different directory with a custom name
❯ python3 sfp.py dump --output-dir a/different/path/this/time/ --name custom_name.bin

# User explicitly does not want to try unlocking (--attempt-unlock true is the default) and just wants to dump the contents of the EEPROM as is.
❯ python3 sfp.py dump --attempt-unlock false

# User knows that the password is 1234 and wants to use that instead of passwords/passwords.yaml before dumping the contents of the EEPROM. If the user was wrong and unlocking didn't work, consider this a failure
❯ python3 sfp.py dump --unlock-password 1234

# User is OK with unlock failing (--ignore-failed-unlock defaults to false)
❯ python3 sfp.py dump --unlock-password 1234 --ignore-failed-unlock true

# User knows that the password is `0x30, 0x31, 0x32, 0x33` and wants to try that before dumping the contents of the EEPROM
❯ python3 sfp.py dump --unlock-password '[0x30, 0x31, 0x32, 0x33]'


# User wants to parse existing bin file. If no input file is specified, default to the most recently created bin file in the default output directory. Default to human readable output to the console.
❯ python3 sfp.py parse

# User has an existing file they want to parse and they want json output to the console
❯ python3 sfp.py parse --input-file dumps/2024-06-01T12:00:00Z.bin --output-format json

# User wants the output to be written to a file instead of the console.
# Infer the format from the extension if provided, else consider it an error if the output format is not specified.
❯ python3 sfp.py parse --input-file dumps/2024-06-01T12:00:00Z.bin --output-file dumps/2024-06-01T12:00:00Z.json

# User wants the output to be written to a file instead of the console. Extension is vague or missing, so require the user to specify the output format explicitly.
❯ python3 sfp.py parse --input-file dumps/2024-06-01T12:00:00Z.bin --output-file dumps/report --output-format yaml

# User wants to attempt finding the unlock password using the default dictionary file.
# Default for --brute-force is true but in this case user sets it to false because they just want to try the passwords in the dictionary file and don't want to brute-force every possible password if the correct password isn't in the dictionary file.
❯ python3 sfp.py crack --brute-force false

# First check the dictionary file user has provided and then attempt to brute force every possible password if the dictionary file doesn't contain the correct password.
❯ python3 sfp.py crack

# User does not want to attempt an unlocked dump after finding the password
# The default for  --dump-after-crack TRUE
❯ python3 sfp.py crack --dump-after-crack false

# User has their own dictionary file
❯ python3 sfp.py crack --dictionary-file path/to/dictionary.yaml
```

Where a cli argument and an environment variable are both available for the same setting, the cli argument should take precedence over the environment variable.
If neither is set, the tool should use a reasonable default (in some cases, I have already told you what the default(s) should be, but in others, you will have to decide what the default should be based on your understanding of the problem and the user experience).

Other things to note:

- Use `uv` and `ty` and `ruff` to ensure that the python code is clean, well formatted, and type checked.
- You may use `uv add ...` and `uv sync ...` to manage dependencies as needed (smbus2 is almost certainly going to be needed, but you may find that you need other dependencies as you go along, and that's fine).
- You can find reference implementation for actions like calculating checkums and cracking passwords at the following URLs:
  - https://raw.githubusercontent.com/palmtop/SFP-reprogrammer/refs/heads/main/set_password.py
  - https://raw.githubusercontent.com/palmtop/SFP-reprogrammer/refs/heads/main/check_password2.py
  - https://raw.githubusercontent.com/palmtop/SFP-reprogrammer/refs/heads/main/calculate_spf_CC_BASE.py
  - https://raw.githubusercontent.com/palmtop/SFP-reprogrammer/refs/heads/main/calculate_file_spf_CC_BASE.py

## clarifications

1. The `crack` examples conflict:
   - The comment says "User wants to brute-force the unlock password using the default dictionary file."
   - The next line says "Default for `--brute-force` is true"
   - But the example command is `python3 sfp.py crack --brute-force false`
   Which behavior do you want for `crack` by default, and what should `--brute-force false` mean relative to trying the dictionary file?

   > Answer: My mistake, I have clarified that a bit further in the above usage examples. The default is to first check the dictionary file and then attempt to brute-force every possible password if the dictionary file doesn't contain the correct password. As this can take a while, the user may wish to only check the dictionary file and not attempt to brute-force every possible password if the correct password isn't in the dictionary file, which is what `--brute-force false` would do.`

2. For `dump --per-module`, what exact binary layout should the single output file use when a module exposes multiple I2C addresses such as `0x50` and `0x51`?
   Possible interpretations are concatenating address dumps in address order, writing only the primary EEPROM, or using some other framing/metadata convention.

   > Answer: concat the dumps in order, almost as if the user had done `cat 0x50.bin 0x51.bin > module.bin`.

3. For `dump`, when the user provides `--unlock-password` and the unlock attempt fails, should the command:
   - fail without writing a dump,
   - write the locked contents anyway,
   - or depend on the success-check flag?

   > Answer: Good question! I have adjusted the usage above to clarify. The behavior will depend on what the `--ignore-failed-unlock` flag is set to.

4. For `crack`, after a password is found, should the command automatically dump the EEPROM contents to disk, or should it stop after reporting the password unless an explicit dump option is added later?


   > Answer: Good question! I have adjusted the usage above to clarify. The behavior depends on ` --dump-after-crack false` flag
