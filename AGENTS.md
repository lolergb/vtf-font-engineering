# Agent entry point

For a request such as “install this”, “instálame esto” or “set up this skill”, read
[INSTALL.md](INSTALL.md) and perform the installation with your tools. Identify the
actual host, use `catalog.json`, install one requested skill and verify the result.
Do not just give the user terminal commands or assume every model has local tools.

For repository maintenance, preserve independent skill packages and their private
memory boundary. Run `python3 tools/check.py` for changed installation/package code.
Do not edit font sources as an installation test, add private receipts to Git or
replace published release assets. Update only the scope requested by the user.
