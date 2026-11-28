import re, ipaddress, sys, json, subprocess
p = sys.argv[1]
routes = re.findall(r"(\d+\.\d+\.\d+\.\d+/\d+) goes to (\w+)", p)
default = re.search(r"Everything else goes to (\w+)", p).group(1)
ip = ipaddress.ip_address(re.search(r"packet goes to (\d+\.\d+\.\d+\.\d+)", p).group(1))
best = max(((ipaddress.ip_network(n, strict=False), i) for n, i in routes if ip in ipaddress.ip_network(n, strict=False)), key=lambda x: x[0].prefixlen, default=(None, default))
print(best[1])
