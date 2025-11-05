from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Regexp
from wtforms.validators import ValidationError
import re
from opencage.geocoder import OpenCageGeocode
import os

def validate_zipcode_field(form, field):
    # Check if zipcode format is valid
    if not re.match(r'^\d{5}$', field.data):
        raise ValidationError('Please enter a valid 5-digit US zipcode')
    
    try:
        # Verify zipcode exists using OpenCage
        geocoder = OpenCageGeocode(os.getenv('OPENCAGE_API_KEY'))
        query = f"{field.data}, United States"
        results = geocoder.geocode(query)
        
        if not results:
            raise ValidationError('Invalid zipcode. Please enter a valid US zipcode.')
    except Exception as e:
        # If API fails, accept the zipcode if it's 5 digits
        if not re.match(r'^\d{5}$', field.data):
            raise ValidationError('Please enter a valid 5-digit US zipcode')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    zipcode = StringField('Zipcode', validators=[
        DataRequired(),
        Regexp(r'^\d{5}$', message='Please enter a valid 5-digit US zipcode'),
        validate_zipcode_field
    ])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', 
        validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class UpdateProfileForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    zipcode = StringField('Zipcode', validators=[
        DataRequired(),
        Regexp(r'^\d{5}$', message='Please enter a valid 5-digit US zipcode'),
        validate_zipcode_field
    ])
    submit = SubmitField('Update Profile')

class WeatherPreferenceForm(FlaskForm):
    min_temp = StringField('Minimum Temperature (°F) - When to open windows', 
        validators=[
            DataRequired(),
            Regexp(r'^\d*\.?\d+$', message='Please enter a valid temperature')
        ])
    max_temp = StringField('Maximum Temperature (°F) - When to close windows', 
        validators=[
            DataRequired(),
            Regexp(r'^\d*\.?\d+$', message='Please enter a valid temperature')
        ])
    enabled = BooleanField('Enable Notifications')
    submit = SubmitField('Save Preferences')

    def validate(self, extra_validators=None):
        if not FlaskForm.validate(self, extra_validators=extra_validators):
            return False
        try:
            min_temp = float(self.min_temp.data)
            max_temp = float(self.max_temp.data)
            if min_temp >= max_temp:
                self.max_temp.errors.append('Maximum temperature must be higher than minimum temperature')
                return False
            if min_temp < -20 or max_temp > 120:
                self.min_temp.errors.append('Temperature must be between -20°F and 120°F')
                return False
            return True
        except ValueError:
            self.min_temp.errors.append('Please enter valid numbers for temperatures')
            return False