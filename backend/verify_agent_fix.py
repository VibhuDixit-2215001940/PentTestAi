
import sys
import os
import unittest
from unittest.mock import MagicMock, patch
import json

# Adjust path to find agent.py
sys.path.append("c:/projects/Security_astra/testing/final/4")

# Mock modules BEFORE importing agent
mock_astra = MagicMock()
mock_astra.run_astra = MagicMock()
sys.modules['astra_scripts.Astra'] = mock_astra
sys.modules['astra_scripts.Astra'].run_astra = mock_astra.run_astra

class TestAgentPayload(unittest.TestCase):
    
    @patch('requests.post')
    @patch('argparse.ArgumentParser.parse_args')
    @patch('shutil.which', return_value="/usr/bin/nmap")
    @patch('platform.system', return_value="Linux")
    @patch('builtins.print') # Suppress print? No, let's allow it for debug, or use side_effect
    def test_run_agent_payload_extraction(self, mock_print, mock_platform, mock_which, mock_args, mock_post):
        try:
            # 1. Setup Mocks
            print("SETTING UP MOCKS")
            
            # Mock CLI args - override with dictionary or object
            args_mock = MagicMock()
            args_mock.target = "127.0.0.1"
            args_mock.backend = "http://mock-backend"
            args_mock.ref = "ref-123"
            mock_args.return_value = args_mock
            
            # Mock identity file logic (avoid file I/O)
            with patch('agent.get_agent_identity', return_value={"agent_id": "test", "ip": "1.2.3.4"}):
                 
                # Mock run_astra returning TUPLE (modified behavior)
                mock_scan_results = {"vulnerabilities": ["vuln1"]}
                mock_html = "<html>Report</html>"
                mock_astra.run_astra.return_value = (mock_scan_results, mock_html)
                
                # Mock requests.post success
                mock_response = MagicMock()
                mock_response.raise_for_status.return_value = None
                mock_response.text = "Success"
                mock_post.return_value = mock_response

                # 2. Run agent module logic
                print("IMPORTING AGENT")
                import agent
                # Force reload if it was already imported? 
                import importlib
                importlib.reload(agent)
                
                print("RUNNING AGENT MAIN")
                # Capture sys.exit
                with self.assertRaises(SystemExit) as cm:
                     # Patch input to exit cleanly
                     with patch('builtins.input', return_value=""):
                         agent.main()
                
                print(f"AGENT EXITED WITH: {cm.exception.code}")

                # 3. Verify assertions
                # Verify run_astra called correctly
                mock_astra.run_astra.assert_called_with(target="127.0.0.1", ref="ref-123", return_results=True)
                
                # Verify post called
                if not mock_post.called:
                    print("ERROR: requests.post was NOT called!")
                    # Check if run_astra was called
                    print(f"run_astra called: {mock_astra.run_astra.called}")
                    if mock_astra.run_astra.called:
                        # Maybe scan_results was empty?
                        print(f"run_astra returned: {mock_astra.run_astra.return_value}")
                
                # Verify post called with CORRECT payload (dictionary results, NOT tuple)
                args, kwargs = mock_post.call_args
                self.assertEqual(args[0], "http://mock-backend")
                payload = kwargs['json']
                
                print("\nCaptured Payload Results Type:", type(payload['results']))
                print("Captured Payload Results:", payload['results'])
                
                self.assertIsInstance(payload['results'], dict)
                self.assertEqual(payload['results'], mock_scan_results)
                self.assertNotEqual(payload['results'], (mock_scan_results, mock_html))
                
                print("SUCCESS: Payload contained dictionary, unpacked from tuple correctly.")

        except Exception as e:
            print(f"\nTEST FAILED WITH EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            raise

if __name__ == '__main__':
    unittest.main()
