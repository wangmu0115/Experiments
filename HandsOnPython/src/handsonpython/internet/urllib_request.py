import urllib.parse
from urllib.request import urlopen

url = "http://httpbin.org/get"
params = {"name1": "42%", "name2": "中国"}
query_string = urllib.parse.urlencode(params)
print(query_string)
u = urlopen(url + "?" + query_string)
resp = u.read()
print(resp)
