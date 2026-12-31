"""Offline configuration regression; live Windows socket/rule checks remain separate."""
import unittest,json,ipaddress
from pathlib import Path
r=Path(__file__).resolve().parents[1]
class OfflinePolicy(unittest.TestCase):
 def test_remote_plugins_disabled(self):
  plugins={x['Name']:x['Enabled'] for x in json.loads((r/'Flightline.uproject').read_text())['Plugins']}
  for name in ('UdpMessaging','TcpMessaging','EditorTelemetry','RuntimeTelemetry','AndroidFileServer','RemoteSession','RemoteControl','PixelStreaming'):self.assertFalse(plugins[name],name)
 def test_http_and_cloud_cache_disabled(self):
  s=(r/'Config/DefaultEngine.ini').read_text();self.assertIn('[HTTP]\nbEnableHttp=False',s);self.assertIn('Installed=(ProjectPak, InstalledProjectPak, EnginePak=InstalledEnginePak, Local=FlightlineLocal)',s);self.assertIn('bAllowNetworkConnection=False',s)
 def test_block_partition_preserves_only_loopback(self):
  networks=[n for v,x in [('0.0.0.0/0','127.0.0.0/8'),('::/0','::1/128')] for n in ipaddress.ip_network(v).address_exclude(ipaddress.ip_network(x))]
  for host,blocked in [('127.0.0.1',False),('127.1.2.3',False),('::1',False),('192.168.1.1',True),('10.0.0.1',True),('8.8.8.8',True),('fe80::1',True),('2001:4860:4860::8888',True)]:
   self.assertEqual(any(ipaddress.ip_address(host) in n for n in networks),blocked,host)
if __name__=='__main__':unittest.main()
