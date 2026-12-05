"""The shop wifi is the same on every computer. Nothing here is read from this one.

Customers always open http://10.42.0.1/ . The program listens on its own port, and the
shop wifi forwards port 80 to that port, so the address never grows a port number.
"""

CUSTOMER_IP = "10.42.0.1"
CUSTOMER_CIDR = "10.42.0.1/24"
CUSTOMER_URL = "http://10.42.0.1/"
CONNECTION = "printO"
BAND = "bg"
CHANNEL = "6"
# WPA2 with AES only. A blank cipher list also offers old WPA, which Samsung phones
# refuse and an iPhone calls weak. Protected frames stay off so WPA3 is not added back.
PROTO = "rsn"
PAIRWISE = "ccmp"
GROUP = "ccmp"
PMF = "disable"
