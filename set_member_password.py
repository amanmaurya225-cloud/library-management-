import getpass
import sys

import MySQLdb
from werkzeug.security import generate_password_hash

import config

if len(sys.argv) != 2:
    print("Usage: python set_member_password.py <member_email>")
    sys.exit(1)

email = sys.argv[1]
password = getpass.getpass("New password for member: ")
if len(password) < 6:
    print("Password must be at least 6 characters.")
    sys.exit(1)

conn = MySQLdb.connect(host=config.DB_HOST, user=config.DB_USER,
                       passwd=config.DB_PASSWORD, db=config.DB_NAME)
cur = conn.cursor()
cur.execute("UPDATE members SET password = %s WHERE email = %s",
            (generate_password_hash(password), email))
conn.commit()
updated = cur.rowcount
conn.close()
print("Password set." if updated else "No member found with that email.")