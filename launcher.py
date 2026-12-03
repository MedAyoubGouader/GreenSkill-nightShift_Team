"""Ouvrir un Studio existant ou lancer une instance locale sur un port libre."""
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import sys
import webbrowser


def main():
    root = Path(__file__).resolve().parent
    for port in range(8765, 8776):
        connection = HTTPConnection('127.0.0.1', port, timeout=1)
        try:
            connection.request('GET', '/api/health')
            response = connection.getresponse()
            payload = response.read(2048)
            if response.status == 200 and json.loads(payload).get('product') == 'greenskill-studio':
                webbrowser.open(f'http://127.0.0.1:{port}')
                print('GreenSkill est deja ouvert dans votre navigateur.')
                return 0
        except (OSError, ValueError):
            pass
        finally:
            connection.close()
        with socket.socket() as probe:
            try:
                probe.bind(('127.0.0.1', port))
            except OSError:
                continue
        return subprocess.call([sys.executable, str(root / 'app.py'), '--port', str(port)], cwd=root)
    print('Aucun port local disponible entre 8765 et 8775.')
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
