# Weather Window App

A Flask web application that helps users optimize their home's natural ventilation by providing notifications about when to open and close windows based on temperature preferences.

## Features

- 🔐 User registration and authentication
- 🌡️ Custom temperature range preferences (set your comfort zone)
- 📍 Location-based weather monitoring via zipcode
- 📧 Automated daily email notifications at 4 AM UTC
- 📊 24-hour temperature forecast analysis
- 🪟 Smart window opening/closing schedule
- 📱 Bootstrap-based responsive design
- ✅ Test email functionality

## How It Works

1. Register with your email and US zipcode
2. Set your comfortable temperature range (e.g., 65°F - 75°F)
3. The app checks weather daily at 4 AM UTC
4. If temperatures will be in your comfort range within 24 hours, you'll receive an email with:
   - Current temperature and recommendation
   - Detailed schedule of when to open/close windows
   - Duration of comfortable temperature periods

## Prerequisites

- Python 3.8+
- pip (Python package installer)
- API keys from:
  - [Tomorrow.io](https://www.tomorrow.io/weather-api/) - Weather data
  - [OpenCage](https://opencagedata.com/) - Geocoding
  - [Brevo](https://www.brevo.com/) - Email notifications

## Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/weather-window-app.git
cd weather-window-app
```

2. **Create a virtual environment:**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

Required environment variables in `.env`:
- `TOMORROW_API_KEY` - Your Tomorrow.io API key
- `OPENCAGE_API_KEY` - Your OpenCage Geocoding API key
- `BREVO_API_KEY` - Your Brevo (Sendinblue) API key
- `SECRET_KEY` - Flask secret key (generate with `python -c "import secrets; print(secrets.token_hex(32))"`)
- `DATABASE_URI` - Database connection string (default: `sqlite:///weather_app.db`)
- `SENDER_EMAIL` - Your sender email address
- `SENDER_NAME` - Display name for emails

## Running the Application

1. **Start the application:**
```bash
python app.py
```

2. **Access the application:**
Open your browser to `http://localhost:5000`

3. **Set up your account:**
   - Register with your email and zipcode
   - Go to Profile to set your temperature preferences
   - Click "Send Test Email" to test the system immediately

## Project Structure

```
weather_app/
├── app.py                  # Main Flask application
├── models.py              # Database models (User, WeatherPreference)
├── forms.py               # WTForms for user input validation
├── weather_service.py     # Weather API integration and analysis
├── email_service.py       # Email notification service
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore            # Git ignore rules
├── static/
│   └── style.css         # Custom CSS styles
├── templates/            # Jinja2 HTML templates
│   ├── base.html
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   └── profile.html
└── logs/                 # Application logs (auto-created)
```

## API Integration

### Tomorrow.io Weather API
- Provides 24-hour temperature forecasts
- 30-minute interval data points
- Free tier: 500 calls/day, 25 calls/hour

### OpenCage Geocoding API
- Converts US zipcodes to lat/long coordinates
- Validates zipcode locations
- Free tier: 2,500 requests/day

### Brevo Email API
- Sends transactional email notifications
- HTML email formatting
- Free tier: 300 emails/day

## Usage

1. **Register:** Create an account with your email and 5-digit US zipcode
2. **Set Preferences:** Configure your minimum and maximum comfortable temperatures
3. **Enable Notifications:** Toggle email notifications on/off in your profile
4. **Test:** Use "Send Test Email" to see what emails look like
5. **Automatic Monitoring:** The system checks weather daily at 4 AM UTC

## Development

### Running in Debug Mode
The app runs in debug mode by default for development. For production, use a WSGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Database
The app uses SQLite by default. To reset the database:

```bash
rm -rf instance/
python -c "from app import app, db; app.app_context().push(); db.create_all()"
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License.

## Troubleshooting

**Import errors:** Make sure you've installed all dependencies with `pip install -r requirements.txt`

**API errors:** Verify your API keys are correct in `.env`

**Email not sending:** Check your Brevo API key and sender email configuration

**Database errors:** Delete the `instance/` folder and restart the app to recreate the database

## Future Enhancements

- [ ] Support for multiple locations per user
- [ ] Mobile app notifications
- [ ] Historical weather data analysis
- [ ] Customizable notification times
- [ ] Weather condition preferences (humidity, wind, etc.)
- [ ] Integration with smart home devices

## Credits

Built with Flask, Bootstrap, Tomorrow.io Weather API, OpenCage Geocoding, and Brevo Email API.