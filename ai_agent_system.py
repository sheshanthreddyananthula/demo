#!/usr/bin/env python3
"""
AI Agent System for Flight Search and YouTube Video Control
Requires pre-installed libraries (see requirements section below)
"""

import os
import re
import json
import webbrowser
import subprocess
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import requests
from bs4 import BeautifulSoup
import speech_recognition as sr
import pyttsx3
import pyautogui
import time
import urllib.parse

# Pre-installed libraries required:
"""
REQUIRED LIBRARIES (install via pip):

pip install requests
pip install beautifulsoup4
pip install selenium
pip install webdriver-manager
pip install speechrecognition
pip install pyttsx3
pip install pyautogui
pip install python-dotenv
pip install openai  # if using OpenAI for NLP
pip install spacy   # for natural language processing
pip install nltk    # alternative NLP library

SYSTEM REQUIREMENTS:
- Chrome browser installed
- Microphone access (for voice commands)
- Screen access permissions (for automation)

For YouTube control:
- Chrome/Firefox browser
- youtube-dl or yt-dlp (optional for advanced features)

Additional installations:
python -m spacy download en_core_web_sm
"""

class AIAgent:
    def __init__(self):
        self.tts_engine = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.setup_tts()
        
        # Flight search websites
        self.flight_sites = {
            'google_flights': 'https://www.google.com/travel/flights',
            'kayak': 'https://www.kayak.com/flights',
            'expedia': 'https://www.expedia.com/Flights',
            'skyscanner': 'https://www.skyscanner.com/',
            'momondo': 'https://www.momondo.com/'
        }
        
        # Common airports dictionary
        self.airports = {
            'new york': 'JFK', 'nyc': 'JFK', 'jfk': 'JFK',
            'los angeles': 'LAX', 'la': 'LAX', 'lax': 'LAX',
            'chicago': 'ORD', 'ord': 'ORD',
            'miami': 'MIA', 'mia': 'MIA',
            'london': 'LHR', 'lhr': 'LHR',
            'paris': 'CDG', 'cdg': 'CDG',
            'tokyo': 'NRT', 'nrt': 'NRT'
        }

    def setup_tts(self):
        """Configure text-to-speech settings"""
        voices = self.tts_engine.getProperty('voices')
        if voices:
            self.tts_engine.setProperty('voice', voices[0].id)
        self.tts_engine.setProperty('rate', 150)
        self.tts_engine.setProperty('volume', 0.8)

    def speak(self, text: str):
        """Convert text to speech"""
        print(f"AI: {text}")
        self.tts_engine.say(text)
        self.tts_engine.runAndWait()

    def listen(self) -> str:
        """Listen for voice input"""
        try:
            with self.microphone as source:
                print("Listening...")
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
            
            text = self.recognizer.recognize_google(audio)
            print(f"User: {text}")
            return text.lower()
        except sr.UnknownValueError:
            return "Could not understand audio"
        except sr.RequestError as e:
            return f"Speech recognition error: {e}"
        except sr.WaitTimeoutError:
            return "No speech detected"

    def parse_flight_query(self, query: str) -> Dict[str, Any]:
        """Parse natural language flight search query"""
        flight_info = {
            'origin': None,
            'destination': None,
            'departure_date': None,
            'return_date': None,
            'passengers': 1,
            'class': 'economy'
        }
        
        # Extract origin and destination
        from_match = re.search(r'from\s+([a-zA-Z\s]+?)(?:\s+to|\s+$)', query)
        to_match = re.search(r'to\s+([a-zA-Z\s]+?)(?:\s+on|\s+leaving|\s+departing|\s+$)', query)
        
        if from_match:
            origin = from_match.group(1).strip().lower()
            flight_info['origin'] = self.airports.get(origin, origin.upper())
        
        if to_match:
            destination = to_match.group(1).strip().lower()
            flight_info['destination'] = self.airports.get(destination, destination.upper())
        
        # Extract dates
        date_patterns = [
            r'on\s+(\w+\s+\d{1,2})',
            r'(\d{1,2}/\d{1,2}/\d{2,4})',
            r'(\d{1,2}-\d{1,2}-\d{2,4})',
            r'(today|tomorrow|next week)'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, query)
            if match:
                date_str = match.group(1)
                flight_info['departure_date'] = self.parse_date(date_str)
                break
        
        # Extract passenger count
        passenger_match = re.search(r'(\d+)\s+passenger', query)
        if passenger_match:
            flight_info['passengers'] = int(passenger_match.group(1))
        
        return flight_info

    def parse_date(self, date_str: str) -> str:
        """Parse date string to YYYY-MM-DD format"""
        today = datetime.now()
        
        if date_str.lower() == 'today':
            return today.strftime('%Y-%m-%d')
        elif date_str.lower() == 'tomorrow':
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        elif date_str.lower() == 'next week':
            return (today + timedelta(days=7)).strftime('%Y-%m-%d')
        
        # Try to parse other formats
        try:
            if '/' in date_str:
                parts = date_str.split('/')
                if len(parts) == 3:
                    month, day, year = parts
                    if len(year) == 2:
                        year = '20' + year
                    return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        except:
            pass
        
        return today.strftime('%Y-%m-%d')

    def search_flights(self, flight_info: Dict[str, Any]):
        """Search for flights using parsed information"""
        if not flight_info['origin'] or not flight_info['destination']:
            self.speak("I need both origin and destination to search for flights.")
            return
        
        self.speak(f"Searching for flights from {flight_info['origin']} to {flight_info['destination']}")
        
        # Use Google Flights as primary search
        base_url = "https://www.google.com/travel/flights"
        
        # Build search URL
        params = {
            'f': '0',  # one way
            'hl': 'en',
            'curr': 'USD'
        }
        
        # Construct the URL
        search_url = f"{base_url}?f=0&hl=en&curr=USD"
        
        # Open in browser
        webbrowser.open(search_url)
        
        # Wait for page to load
        time.sleep(3)
        
        # Automate form filling using pyautogui
        try:
            # This is a basic example - you may need to adjust coordinates
            # based on your screen resolution and browser
            self.automate_flight_search(flight_info)
        except Exception as e:
            print(f"Automation error: {e}")
            self.speak("I've opened the flight search page. Please fill in the details manually.")

    def automate_flight_search(self, flight_info: Dict[str, Any]):
        """Automate flight search form filling"""
        time.sleep(2)
        
        # Click on origin field and enter data
        # Note: These coordinates are approximate and may need adjustment
        try:
            # Find and click origin field
            pyautogui.click(400, 300)  # Adjust coordinates
            time.sleep(1)
            pyautogui.typewrite(flight_info['origin'])
            time.sleep(1)
            pyautogui.press('tab')
            
            # Enter destination
            time.sleep(1)
            pyautogui.typewrite(flight_info['destination'])
            time.sleep(1)
            pyautogui.press('tab')
            
            # Enter date if available
            if flight_info['departure_date']:
                time.sleep(1)
                # Format date for input
                date_formatted = flight_info['departure_date'].replace('-', '/')
                pyautogui.typewrite(date_formatted)
            
            # Click search button
            time.sleep(1)
            pyautogui.press('enter')
            
        except Exception as e:
            print(f"Automation failed: {e}")

    def parse_youtube_query(self, query: str) -> Dict[str, Any]:
        """Parse YouTube search query"""
        youtube_info = {
            'action': None,
            'search_term': None,
            'video_url': None
        }
        
        # Determine action
        if 'play' in query or 'watch' in query:
            youtube_info['action'] = 'play'
        elif 'search' in query or 'find' in query:
            youtube_info['action'] = 'search'
        elif 'pause' in query:
            youtube_info['action'] = 'pause'
        elif 'stop' in query:
            youtube_info['action'] = 'stop'
        elif 'volume up' in query or 'louder' in query:
            youtube_info['action'] = 'volume_up'
        elif 'volume down' in query or 'quieter' in query:
            youtube_info['action'] = 'volume_down'
        
        # Extract search term
        search_patterns = [
            r'play\s+(.+)',
            r'search\s+for\s+(.+)',
            r'find\s+(.+)',
            r'watch\s+(.+)'
        ]
        
        for pattern in search_patterns:
            match = re.search(pattern, query)
            if match:
                youtube_info['search_term'] = match.group(1).strip()
                break
        
        return youtube_info

    def handle_youtube(self, youtube_info: Dict[str, Any]):
        """Handle YouTube operations"""
        action = youtube_info['action']
        
        if action == 'play' and youtube_info['search_term']:
            self.play_youtube_video(youtube_info['search_term'])
        elif action == 'search' and youtube_info['search_term']:
            self.search_youtube(youtube_info['search_term'])
        elif action == 'pause':
            self.control_youtube_playback('pause')
        elif action == 'stop':
            self.control_youtube_playback('stop')
        elif action == 'volume_up':
            self.control_youtube_volume('up')
        elif action == 'volume_down':
            self.control_youtube_volume('down')
        else:
            self.speak("I'm not sure what you want me to do with YouTube.")

    def play_youtube_video(self, search_term: str):
        """Search and play YouTube video"""
        self.speak(f"Searching for {search_term} on YouTube")
        
        # Create YouTube search URL
        search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(search_term)}"
        
        # Open YouTube search
        webbrowser.open(search_url)
        time.sleep(3)
        
        # Click on first video (approximate coordinates)
        try:
            # Wait for page load
            time.sleep(2)
            # Click on first video thumbnail (coordinates may need adjustment)
            pyautogui.click(300, 250)
            self.speak("Playing the first video from search results")
        except Exception as e:
            print(f"Could not auto-click video: {e}")
            self.speak("YouTube search opened. Please click on the video you want to watch.")

    def search_youtube(self, search_term: str):
        """Open YouTube search without auto-playing"""
        search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(search_term)}"
        webbrowser.open(search_url)
        self.speak(f"Opened YouTube search for {search_term}")

    def control_youtube_playback(self, action: str):
        """Control YouTube playback using keyboard shortcuts"""
        try:
            if action == 'pause':
                pyautogui.press('space')
                self.speak("Pausing video")
            elif action == 'stop':
                pyautogui.press('space')  # Pause
                pyautogui.press('home')   # Go to beginning
                self.speak("Stopping video")
        except Exception as e:
            print(f"Playback control error: {e}")

    def control_youtube_volume(self, direction: str):
        """Control YouTube volume"""
        try:
            if direction == 'up':
                pyautogui.press('up')
                self.speak("Volume up")
            elif direction == 'down':
                pyautogui.press('down')
                self.speak("Volume down")
        except Exception as e:
            print(f"Volume control error: {e}")

    def process_command(self, command: str):
        """Process natural language command"""
        command = command.lower().strip()
        
        # Check for flight-related keywords
        flight_keywords = ['flight', 'fly', 'airline', 'ticket', 'travel', 'book']
        youtube_keywords = ['youtube', 'video', 'play', 'watch', 'music']
        
        if any(keyword in command for keyword in flight_keywords):
            flight_info = self.parse_flight_query(command)
            self.search_flights(flight_info)
        
        elif any(keyword in command for keyword in youtube_keywords):
            youtube_info = self.parse_youtube_query(command)
            self.handle_youtube(youtube_info)
        
        elif 'quit' in command or 'exit' in command or 'bye' in command:
            self.speak("Goodbye!")
            return False
        
        else:
            self.speak("I can help you search for flights or control YouTube. What would you like to do?")
        
        return True

    def run(self):
        """Main execution loop"""
        self.speak("Hello! I'm your AI agent. I can help you search for flights or control YouTube videos.")
        self.speak("You can say things like 'find flights from New York to Los Angeles' or 'play relaxing music on YouTube'")
        
        while True:
            print("\nOptions:")
            print("1. Type your command")
            print("2. Speak your command (say 'listen')")
            print("3. Type 'quit' to exit")
            
            user_input = input("\nWhat would you like to do? ").strip().lower()
            
            if user_input == 'listen':
                self.speak("Listening for your command...")
                command = self.listen()
                if "could not understand" not in command.lower():
                    if not self.process_command(command):
                        break
                else:
                    self.speak("Sorry, I couldn't understand. Please try again.")
            
            elif user_input in ['quit', 'exit', 'bye']:
                self.speak("Goodbye!")
                break
            
            else:
                if not self.process_command(user_input):
                    break


# Example usage and testing
def main():
    """Main function to run the AI agent"""
    print("Starting AI Agent...")
    print("Make sure you have installed all required libraries!")
    
    try:
        agent = AIAgent()
        agent.run()
    except KeyboardInterrupt:
        print("\nAgent stopped by user.")
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure all required libraries are installed and you have proper permissions.")


if __name__ == "__main__":
    main()


# Additional utility functions
class WebAutomation:
    """Additional web automation utilities"""
    
    @staticmethod
    def take_screenshot(filename: str = None):
        """Take a screenshot"""
        if not filename:
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        return filename
    
    @staticmethod
    def get_screen_info():
        """Get screen resolution info"""
        width, height = pyautogui.size()
        return {'width': width, 'height': height}
    
    @staticmethod
    def find_text_on_screen(text: str):
        """Find text on screen (requires OCR libraries)"""
        # This would require pytesseract installation
        # pip install pytesseract pillow
        pass


# Configuration template
CONFIG_TEMPLATE = """
# Configuration file for AI Agent
# Rename this to config.py and fill in your details

# API Keys (if needed)
OPENAI_API_KEY = "your_openai_api_key_here"
GOOGLE_API_KEY = "your_google_api_key_here"

# Browser settings
DEFAULT_BROWSER = "chrome"  # or "firefox"

# Voice settings
TTS_RATE = 150
TTS_VOLUME = 0.8

# Automation settings
AUTOMATION_DELAY = 1.0  # seconds between actions
SCREENSHOT_ENABLED = True
"""