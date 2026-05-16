import smtplib
import configparser
import logging
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from urllib.request import urlopen
from urllib.error import URLError


class LottoMailer:
    def __init__(self, config_path='config.ini', log_path='lotto_mail.log'):
        config = configparser.ConfigParser()
        config.read(config_path)

        self.sender = config['email']['sender']
        self.password = config['email']['password']
        self.recipients = [r.strip() for r in config['email']['recipients'].split(',')]

        self.logger = logging.getLogger('LottoMailer')
        self.logger.setLevel(logging.INFO)
        handler = logging.FileHandler(log_path, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
        self.logger.addHandler(handler)

    def _get_host_info(self):
        """현재장비의 호스트명, 로컬IP, 공인IP를 가져온다"""
        #호스트명
        try:
            hostname = socket.gethostname()
        except Exception:
            hostname = "Unknown"
        #로컬내부 IP
        local_ip = "Unknown"
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                #실제 연결하지않고 라우팅 테이블만 사용
                s.connect(("8.8.8.8",80))
                local_ip = s.getsockname()[0]
        except Exception:
            try:
                local_ip = socket.gethostbyname(socket.gethostname())
            except Exception:
                pass
        #공인(외부)IP - 외부서비스에 문의해서 얻어옴
        public_ip = "Unavailable"
        for url in ("https://api.ipify.org","https://ifconfig.me/ip","https://ipinfo.io/ip"):
            try:
                with urlopen(url,timeout=3) as resp:
                    public_ip = resp.read().decode().strip()
                    if public_ip:
                        break
            except (URLError, Exception):
                continue
        return hostname, local_ip, public_ip

    def _build_body(self, games, latest_draw):
        today = datetime.now().strftime('%Y-%m-%d')
        hostname, local_ip, public_ip = self._get_host_info()
        lines = [
            f"({latest_draw}회차) 이후 생성된 로또번호",
            f"(생성날짜:{today})",
            "=" * 40,
        ]
        for i, numbers in enumerate(games, 1):
            nums_str = ', '.join(str(n) for n in numbers)
            lines.append(f"게임 {i}:    {nums_str}")
        lines.append("=" * 40)
        lines.append("[발송장비정보]")
        lines.append(f"\tHostname\t:{hostname}")
        lines.append(f"\tLocalIP\t:{local_ip}")
        lines.append(f"\tPublicIP\t:{public_ip}")
        lines.append("=" * 40)
        return '\n'.join(lines)

    def send(self, games, latest_draw):
        today = datetime.now().strftime('%Y-%m-%d')
        subject = f"({latest_draw}회차) 이후 생성된 로또번호 (생성날짜:{today})"
        body = self._build_body(games, latest_draw)

        msg = MIMEMultipart()
        msg['From'] = self.sender
        msg['To'] = ', '.join(self.recipients)
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))

        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(self.sender, self.password)
            server.sendmail(self.sender, self.recipients, msg.as_string())

        self.logger.info(f"To: {', '.join(self.recipients)} | {body}")
        print(f"Email sent to: {', '.join(self.recipients)} | {body}")
