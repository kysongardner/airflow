from flask import Flask, render_template, flash, redirect, url_for, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from urllib.parse import urlparse as url_parse
from models import db, User, WeatherPreference
from forms import LoginForm, RegistrationForm, UpdateProfileForm, WeatherPreferenceForm
import os
from dotenv import load_dotenv
from datetime import datetime
import pytz
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from weather_service import get_geocoding, get_weather_forecast
from email_service import send_weather_notification_with_window

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URI')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(id):
    return db.session.get(User, int(id))

@app.route('/')
def home():
    return render_template('home.html', datetime=datetime)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid email or password', 'danger')
            return redirect(url_for('login'))
        
        login_user(user, remember=form.remember_me.data)
        
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('home')
        return redirect(next_page)
    return render_template('login.html', form=form, datetime=datetime)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = RegistrationForm()
    if form.validate_on_submit():
        try:
            # Get coordinates from zipcode
            geocoding_data = get_geocoding(form.zipcode.data)
            if not geocoding_data:
                flash('Invalid zipcode')
                return redirect(url_for('register'))
            
            user = User(email=form.email.data,
                       zipcode=form.zipcode.data,
                       timezone=geocoding_data['timezone'],
                       latitude=geocoding_data['lat'],
                       longitude=geocoding_data['lng'])
            user.set_password(form.password.data)
            db.session.add(user)
            
            # Create default weather preferences
            pref = WeatherPreference(user=user)
            db.session.add(pref)
            
            db.session.commit()
            flash('Congratulations, you are now registered!')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Error during registration: {str(e)}')
            return redirect(url_for('register'))
    return render_template('register.html', form=form, datetime=datetime)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = UpdateProfileForm(obj=current_user)
    pref_form = WeatherPreferenceForm(obj=current_user.weather_preferences[0] if current_user.weather_preferences else None)
    
    if form.validate_on_submit():
        try:
            geocoding_data = get_geocoding(form.zipcode.data)
            if not geocoding_data:
                flash('Unable to validate zipcode location. Please try again.', 'danger')
                return render_template('profile.html', form=form, pref_form=pref_form, datetime=datetime)
            
            current_user.email = form.email.data
            current_user.zipcode = form.zipcode.data
            current_user.timezone = geocoding_data['timezone']
            current_user.latitude = geocoding_data['lat']
            current_user.longitude = geocoding_data['lng']
            db.session.commit()
            flash('Profile updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash('Error updating profile. Please try again.', 'danger')
            app.logger.error(f"Profile update error: {str(e)}")
            return render_template('profile.html', form=form, pref_form=pref_form, datetime=datetime)
    
    if pref_form.validate_on_submit():
        try:
            pref = current_user.weather_preferences[0]
            pref.min_temp = float(pref_form.min_temp.data)
            pref.max_temp = float(pref_form.max_temp.data)
            pref.enabled = pref_form.enabled.data
            db.session.commit()
            flash('Weather preferences updated successfully!')
        except Exception as e:
            flash(f'Error updating preferences: {str(e)}')
    
    return render_template('profile.html', form=form, pref_form=pref_form, datetime=datetime)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))

def check_weather():
    """
    Check weather for all users and send ONE email per day if temperature 
    will be within their comfort range in the next 24 hours.
    """
    with app.app_context():
        users = User.query.all()
        for user in users:
            if not user.weather_preferences or not user.weather_preferences[0].enabled:
                continue
                
            try:
                pref = user.weather_preferences[0]
                
                # Check if we already sent a notification today (use timezone-aware UTC)
                from datetime import timezone as tz
                today = datetime.now(tz.utc).date()
                if pref.last_notification_date == today:
                    app.logger.info(f"Already sent notification to user {user.id} today, skipping")
                    continue
                
                app.logger.info(f"Checking weather for user {user.id}")
                forecast = get_weather_forecast(user.latitude, user.longitude)
                if not forecast:
                    app.logger.error(f"No forecast data for user {user.id}")
                    continue
                
                # Send comprehensive email with window schedule
                # This function only sends if temperature will be in range
                email_sent = send_weather_notification_with_window(
                    user.email,
                    pref.min_temp,
                    pref.max_temp,
                    forecast,
                    user.timezone
                )
                
                if email_sent:
                    # Update last notification date to prevent duplicate emails
                    pref.last_notification_date = today
                    db.session.commit()
                    app.logger.info(f"Email sent successfully to {user.email}")
                else:
                    app.logger.error(f"Failed to send email to {user.email}")
                    
            except Exception as e:
                app.logger.error(f"Error processing weather for user {user.id}: {str(e)}", exc_info=True)

@app.route('/test_email')
@login_required
def test_email():
    try:
        user = current_user
        
        # Check if user has weather preferences
        if not user.weather_preferences:
            flash('Please set your weather preferences first.', 'warning')
            return redirect(url_for('profile'))
        
        app.logger.info(f"Test email requested by user {user.id} ({user.email})")
        
        # Get weather forecast
        forecast = get_weather_forecast(user.latitude, user.longitude)
        
        if not forecast:
            app.logger.error(f"No forecast data for user {user.id}")
            flash('Unable to fetch weather forecast. Please check your API keys and try again.', 'error')
            return redirect(url_for('profile'))
            
        pref = user.weather_preferences[0]
        app.logger.info(f"Forecast retrieved: {len(forecast)} data points for user {user.id}")
        
        # Send email with temperature analysis
        email_sent = send_weather_notification_with_window(
            user.email,
            pref.min_temp,
            pref.max_temp,
            forecast,
            user.timezone
        )
        
        if email_sent:
            app.logger.info(f"Test email sent successfully to {user.email}")
            flash('Test email sent successfully! Check your inbox.', 'success')
        else:
            app.logger.error(f"Failed to send test email to {user.email}")
            flash('No email sent. Temperature may not be in your comfort range in the next 24 hours, or there was an API error.', 'warning')
            
    except Exception as e:
        app.logger.error(f"Error sending test email: {str(e)}", exc_info=True)
        flash(f'Error sending test email: {str(e)}', 'error')
        
    return redirect(url_for('profile'))

def init_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_weather, 'cron', hour=4, timezone='UTC')
    scheduler.start()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    init_scheduler()
    app.run(debug=True)