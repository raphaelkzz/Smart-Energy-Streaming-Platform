"""Generate a single Render environment value. Do not commit the output."""
import getpass
import json
import os
from pwdlib import PasswordHash


def generate(passwords):
    if len(set(passwords.values())) != 2 or any(not 12 <= len(v) <= 128 for v in passwords.values()):
        raise ValueError('Choose two distinct passwords of 12 to 128 characters')
    hasher = PasswordHash.recommended()
    return json.dumps({name: hasher.hash(value) for name, value in passwords.items()}, separators=(',', ':'))


if __name__ == '__main__':
    print(generate({name: os.getenv('TEST_' + name.upper()) or getpass.getpass(name + ': ')
                    for name in ('admin_dien', 'demo_dien')}))
