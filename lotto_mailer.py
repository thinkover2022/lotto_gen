
import smtplib
import configparser
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime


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

    def _build_body(self, games, latest_draw):
        today = datetime.now().strftime('%Y-%m-%d')
        lines = [
            f"({latest_draw}회차) 이후 생성된 로또번호",
            f"(생성날짜:{today})",
            "=" * 40,
        ]
        for i, numbers in enumerate(games, 1):
            nums_str = ', '.join(str(n) for n in numbers)
            lines.append(f"게임 {i}:    {nums_str}")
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
        print(f"Email sent to: {', '.join(self.recipients)}")
