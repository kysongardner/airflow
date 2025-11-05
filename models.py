from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    zipcode = db.Column(db.String(10), nullable=False)
    timezone = db.Column(db.String(50), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    weather_preferences = db.relationship(
        'WeatherPreference',
        backref='user',
        lazy='select',
        cascade='all, delete-orphan',
        uselist=True
    )
    weather_notifications = db.relationship(
        'WeatherNotification',
        backref='user',
        lazy='select',
        cascade='all, delete-orphan',
        uselist=True
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.email}>'

class WeatherPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    min_temp = db.Column(db.Float, default=65.0, nullable=False)
    max_temp = db.Column(db.Float, default=70.0, nullable=False)
    enabled = db.Column(db.Boolean, default=True, nullable=False)
    last_notification_date = db.Column(db.Date)  # Track date of last notification sent
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __init__(self, **kwargs):
        super(WeatherPreference, self).__init__(**kwargs)
        if self.min_temp is None:
            self.min_temp = 65.0
        if self.max_temp is None:
            self.max_temp = 70.0
        if self.enabled is None:
            self.enabled = True
    
    def __repr__(self):
        return f'<WeatherPreference user_id={self.user_id} min={self.min_temp} max={self.max_temp}>'

class WeatherNotification(db.Model):
    __tablename__ = 'weather_notification'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    temperature = db.Column(db.Float, nullable=False)
    action = db.Column(db.String(20), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    sent = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<WeatherNotification user_id={self.user_id} temp={self.temperature} action={self.action}>'