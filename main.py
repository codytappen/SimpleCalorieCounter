from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.window import Window
from kivy.metrics import dp
from kivy_garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg
import matplotlib.pyplot as plt
import requests
from collections import defaultdict
from datetime import date
import cv2
from pyzbar.pyzbar import decode
from plyer import camera
import json
import os

Window.size = (400, 600)
Window.clearcolor = (0.95, 0.95, 0.95, 1)  # Light gray background like iOS

# iOS-like colors
IOS_BLUE = (0.0, 0.48, 1.0, 1)
IOS_GRAY = (0.8, 0.8, 0.8, 1)
IOS_WHITE = (1, 1, 1, 1)

class StyledButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_color = IOS_BLUE
        self.color = IOS_WHITE
        self.font_size = dp(16)
        self.size_hint_y = None
        self.height = dp(44)  # iOS standard button height

class StyledTextInput(TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_color = IOS_WHITE
        self.foreground_color = (0, 0, 0, 1)
        self.font_size = dp(16)
        self.padding = [dp(10), dp(10)]
        self.size_hint_y = None
        self.height = dp(44)

class StyledLabel(Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.color = (0, 0, 0, 1)
        self.font_size = dp(16)

# FatSecret API credentials (replace with your own)
FATSECRET_KEY = 'your_api_key_here'
FATSECRET_SECRET = 'your_api_secret_here'

class LogScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        self.progress_label = StyledLabel(text=self.get_progress())
        layout.add_widget(self.progress_label)
        
        # Pie chart area
        self.chart_area = BoxLayout(size_hint_y=None, height=dp(250))
        layout.add_widget(self.chart_area)
        
        # Input section
        input_layout = GridLayout(cols=2, size_hint_y=None, height=dp(220), spacing=dp(5))
        input_layout.add_widget(StyledLabel(text='Food name:'))
        self.name_input = StyledTextInput()
        input_layout.add_widget(self.name_input)
        
        input_layout.add_widget(StyledLabel(text='Calories:'))
        self.cal_input = StyledTextInput(input_filter='int')
        input_layout.add_widget(self.cal_input)
        
        input_layout.add_widget(StyledLabel(text='Protein (g):'))
        self.protein_input = StyledTextInput(input_filter='float')
        input_layout.add_widget(self.protein_input)
        
        input_layout.add_widget(StyledLabel(text='Fiber (g):'))
        self.fiber_input = StyledTextInput(input_filter='float')
        input_layout.add_widget(self.fiber_input)
        
        input_layout.add_widget(StyledLabel(text='Carbs (g):'))
        self.carbs_input = StyledTextInput(input_filter='float')
        input_layout.add_widget(self.carbs_input)
        
        input_layout.add_widget(StyledLabel(text='Fat (g):'))
        self.fat_input = StyledTextInput(input_filter='float')
        input_layout.add_widget(self.fat_input)
        
        layout.add_widget(input_layout)
        
        add_btn = StyledButton(text='Add Food')
        add_btn.bind(on_press=self.add_food)
        layout.add_widget(add_btn)
        
        # List
        scroll = ScrollView()
        self.food_list = GridLayout(cols=1, size_hint_y=None, spacing=dp(5))
        self.food_list.bind(minimum_height=self.food_list.setter('height'))
        scroll.add_widget(self.food_list)
        layout.add_widget(scroll)
        
        self.add_widget(layout)
        self.update_display()
    
    def get_progress(self):
        today = date.today()
        total = sum(f['calories'] for f in self.app.foods_by_date.get(today, []))
        return f'Today: {total} / {self.app.goal} calories'
    
    def add_food(self, instance):
        name = self.name_input.text.strip()
        try:
            cal = int(self.cal_input.text)
            protein = float(self.protein_input.text or 0)
            fiber = float(self.fiber_input.text or 0)
            carbs = float(self.carbs_input.text or 0)
            fat = float(self.fat_input.text or 0)
        except ValueError:
            return
        if name:
            today = date.today()
            food = {'name': name, 'calories': cal, 'protein': protein, 'fiber': fiber, 'carbs': carbs, 'fat': fat}
            self.app.foods_by_date[today].append(food)
            self.app.save_data()
            self.update_display()
            self.clear_inputs()
    
    def clear_inputs(self):
        self.name_input.text = ''
        self.cal_input.text = ''
        self.protein_input.text = ''
        self.fiber_input.text = ''
        self.carbs_input.text = ''
        self.fat_input.text = ''
    
    def update_display(self):
        self.food_list.clear_widgets()
        today = date.today()
        foods = self.app.foods_by_date.get(today, [])
        for food in foods:
            text = f"{food['name']}: {food['calories']} cal, P:{food['protein']}g, F:{food['fiber']}g, C:{food['carbs']}g, Fat:{food['fat']}g"
            label = StyledLabel(text=text, size_hint_y=None, height=dp(40))
            self.food_list.add_widget(label)
        self.progress_label.text = self.get_progress()
        
        # Update pie chart
        self.chart_area.clear_widgets()
        if foods:
            sizes = [f['calories'] for f in foods]
            total = sum(sizes)
            remaining = max(0, self.app.goal - total)
            if remaining > 0:
                sizes.append(remaining)
                labels = [f['name'] for f in foods] + ['Remaining']
            else:
                labels = [f['name'] for f in foods]
            fig, ax = plt.subplots()
            ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
            ax.axis('equal')
            self.chart_area.add_widget(FigureCanvasKivyAgg(fig))
        else:
            # No foods, show empty pie or message
            fig, ax = plt.subplots()
            ax.pie([1], labels=['No food logged'], colors=['lightgray'])
            ax.axis('equal')
            self.chart_area.add_widget(FigureCanvasKivyAgg(fig))

class ViewScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        refresh_btn = StyledButton(text='Refresh View')
        refresh_btn.bind(on_press=self.update_view)
        layout.add_widget(refresh_btn)
        scroll = ScrollView()
        self.view_list = GridLayout(cols=1, size_hint_y=None, spacing=dp(5))
        self.view_list.bind(minimum_height=self.view_list.setter('height'))
        scroll.add_widget(self.view_list)
        layout.add_widget(scroll)
        self.add_widget(layout)
        self.update_view(None)
    
    def update_view(self, instance):
        self.view_list.clear_widgets()
        for d in sorted(self.app.foods_by_date.keys()):
            total_cal = sum(f['calories'] for f in self.app.foods_by_date[d])
            label = StyledLabel(text=f'{d}: {total_cal} calories', size_hint_y=None, height=dp(40))
            self.view_list.add_widget(label)

class ScanScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        scan_btn = StyledButton(text='Scan Barcode')
        scan_btn.bind(on_press=self.scan_food)
        layout.add_widget(scan_btn)
        self.result_label = StyledLabel(text='Scan a barcode to add food')
        layout.add_widget(self.result_label)
        self.add_widget(layout)
    
    def scan_food(self, instance):
        try:
            filepath = camera.take_picture()
            img = cv2.imread(filepath)
            barcodes = decode(img)
            if barcodes:
                barcode = barcodes[0].data.decode('utf-8')
                food = self.get_food_from_api(barcode)
                if food:
                    today = date.today()
                    self.app.foods_by_date[today].append(food)
                    self.app.save_data()
                    self.result_label.text = f'Added: {food["name"]}'
                    self.app.sm.get_screen('log').update_display()
                else:
                    self.result_label.text = 'Food not found'
            else:
                self.result_label.text = 'No barcode detected'
        except Exception as e:
            self.result_label.text = f'Error: {str(e)}'
    
    def get_food_from_api(self, barcode):
        # Mock or implement FatSecret API call
        # For real: use OAuth to call food.find_id_for_barcode
        # Here, return a sample food
        return {'name': f'Food from barcode {barcode}', 'calories': 100, 'protein': 5, 'fiber': 2, 'carbs': 10, 'fat': 3}

class SettingsScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        layout.add_widget(StyledLabel(text='Calorie Goal'))
        self.goal_input = StyledTextInput(text=str(self.app.goal), input_filter='int')
        layout.add_widget(self.goal_input)
        save_btn = StyledButton(text='Save Goal')
        save_btn.bind(on_press=self.save_goal)
        layout.add_widget(save_btn)
        self.status_label = StyledLabel(text='')
        layout.add_widget(self.status_label)
        self.add_widget(layout)
    
    def save_goal(self, instance):
        try:
            goal = int(self.goal_input.text)
            self.app.goal = goal
            self.app.save_data()
            self.status_label.text = 'Goal saved!'
        except ValueError:
            self.status_label.text = 'Invalid number'

class CalorieApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_file = os.path.join(os.path.dirname(__file__), 'calorie_data.json')
        self.foods_by_date = defaultdict(list)
        self.goal = 2000  # default
        self.load_data()
    
    def save_data(self):
        data = {str(d): foods for d, foods in self.foods_by_date.items()}
        data['goal'] = self.goal
        with open(self.data_file, 'w') as f:
            json.dump(data, f)
    
    def load_data(self):
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r') as f:
                data = json.load(f)
            for d_str, foods in data.items():
                if d_str == 'goal':
                    self.goal = data['goal']
                else:
                    d = date.fromisoformat(d_str)
                    self.foods_by_date[d] = foods
    
    def build(self):
        self.sm = ScreenManager()
        self.sm.add_widget(LogScreen(self, name='log'))
        self.sm.add_widget(ViewScreen(self, name='view'))
        self.sm.add_widget(ScanScreen(self, name='scan'))
        self.sm.add_widget(SettingsScreen(self, name='settings'))
        
        # Navigation at bottom like iOS tab bar
        nav_layout = BoxLayout(size_hint_y=None, height=dp(50), spacing=0)
        nav_layout.add_widget(StyledButton(text='Log', on_press=lambda x: setattr(self.sm, 'current', 'log')))
        nav_layout.add_widget(StyledButton(text='View', on_press=lambda x: setattr(self.sm, 'current', 'view')))
        nav_layout.add_widget(StyledButton(text='Scan', on_press=lambda x: setattr(self.sm, 'current', 'scan')))
        nav_layout.add_widget(StyledButton(text='Settings', on_press=lambda x: setattr(self.sm, 'current', 'settings')))
        
        root = BoxLayout(orientation='vertical')
        root.add_widget(self.sm)
        root.add_widget(nav_layout)
        return root

if __name__ == '__main__':
    CalorieApp().run()