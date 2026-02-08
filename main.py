import json
import os
from datetime import datetime
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.uix.recycleboxlayout import RecycleBoxLayout
from kivy.uix.behaviors import FocusBehavior
from kivy.uix.recycleview.layout import LayoutSelectionBehavior
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.properties import BooleanProperty, StringProperty, NumericProperty
from kivy.metrics import dp
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.clock import Clock

# Устанавливаем размер окна для мобильных устройств
Window.size = (360, 640)


class FamilyWallet:
    def __init__(self):
        self.family_members = {}
        self.load_data()

    def add_member(self, name):
        """Добавление нового члена семьи"""
        if name.strip() and name not in self.family_members:
            self.family_members[name] = {
                'income': 0,
                'expenses': 0,
                'transactions': []
            }
            self.save_data()
            return True
        return False

    def remove_member(self, name):
        """Удаление члена семьи"""
        if name in self.family_members:
            del self.family_members[name]
            self.save_data()
            return True
        return False

    def add_transaction(self, name, transaction_type, amount, description=""):
        """Добавление транзакций"""
        if name in self.family_members:
            if transaction_type == 'Доход':
                self.family_members[name]['income'] += amount
            elif transaction_type == 'Расход':
                self.family_members[name]['expenses'] += amount

            transaction = {
                'type': transaction_type,
                'amount': amount,
                'description': description,
                'date': datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            self.family_members[name]['transactions'].append(transaction)
            self.save_data()
            return True
        return False

    def get_statistics(self):
        """Получение статистики по всем членам семьи"""
        stats = {
            'members': {},
            'total_income': 0,
            'total_expenses': 0
        }

        for name, data in self.family_members.items():
            balance = data['income'] - data['expenses']
            stats['members'][name] = {
                'income': data['income'],
                'expenses': data['expenses'],
                'balance': balance,
                'transactions': data['transactions']
            }
            stats['total_income'] += data['income']
            stats['total_expenses'] += data['expenses']

        stats['total_balance'] = stats['total_income'] - stats['total_expenses']
        return stats

    def save_data(self):
        """Сохранение данных в файл"""
        data = {
            'family_members': self.family_members
        }
        with open('family_wallet_data.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def load_data(self):
        """Загрузка данных из файла"""
        if os.path.exists('family_wallet_data.json'):
            try:
                with open('family_wallet_data.json', 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.family_members = data.get('family_members', {})
            except:
                self.family_members = {}


class SelectableRecycleBoxLayout(FocusBehavior, LayoutSelectionBehavior,
                                 RecycleBoxLayout):
    pass


class SelectableLabel(RecycleDataViewBehavior, Label):
    index = None
    selected = BooleanProperty(False)
    selectable = BooleanProperty(True)

    def refresh_view_attrs(self, rv, index, data):
        self.index = index
        return super().refresh_view_attrs(rv, index, data)

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if self.collide_point(*touch.pos) and self.selectable:
            return self.parent.select_with_touch(self.index, touch)

    def apply_selection(self, rv, index, is_selected):
        self.selected = is_selected


class MembersRV(RecycleView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data = []
        self.viewclass = 'SelectableLabel'
        self.layout_manager = SelectableRecycleBoxLayout(orientation='vertical')

    def update_data(self, members):
        self.data = [{'text': member} for member in members]


class BaseScreen(Screen):
    def show_message(self, title, message):
        """Показ сообщения"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text=message))
        btn = Button(text='OK', size_hint=(1, 0.3))

        popup = Popup(title=title, content=content, size_hint=(0.8, 0.4))
        btn.bind(on_release=popup.dismiss)
        content.add_widget(btn)
        popup.open()


class MembersScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.wallet = App.get_running_app().wallet
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)

        # Заголовок
        title = Label(text='Участники семьи', font_size='24sp', bold=True,
                      size_hint=(1, 0.1))
        layout.add_widget(title)

        # Форма добавления участника
        add_layout = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.2))
        add_layout.add_widget(Label(text='Добавить участника:', font_size='16sp'))

        input_layout = BoxLayout(orientation='horizontal', spacing=10, size_hint=(1, 0.5))
        self.member_input = TextInput(hint_text='Имя участника', multiline=False,
                                      size_hint=(0.7, 1))
        add_btn = Button(text='+', font_size='20sp', size_hint=(0.3, 1))
        add_btn.bind(on_press=self.add_member)

        input_layout.add_widget(self.member_input)
        input_layout.add_widget(add_btn)
        add_layout.add_widget(input_layout)
        layout.add_widget(add_layout)

        # Список участников
        list_layout = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.6))
        list_layout.add_widget(Label(text='Список участников:', font_size='16sp'))

        scroll = ScrollView(size_hint=(1, 0.9))
        self.members_list = GridLayout(cols=1, spacing=10, size_hint_y=None)
        self.members_list.bind(minimum_height=self.members_list.setter('height'))
        scroll.add_widget(self.members_list)
        list_layout.add_widget(scroll)

        # Кнопка удаления
        remove_btn = Button(text='Удалить выбранного', background_color=(0.8, 0.2, 0.2, 1),
                            size_hint=(1, 0.1))
        remove_btn.bind(on_press=self.remove_member)
        list_layout.add_widget(remove_btn)

        layout.add_widget(list_layout)

        # Кнопка перехода к транзакциям
        nav_btn = Button(text='Перейти к транзакциям →', size_hint=(1, 0.1))
        nav_btn.bind(on_press=self.go_to_transactions)
        layout.add_widget(nav_btn)

        self.add_widget(layout)
        self.update_members_list()

    def update_members_list(self):
        self.members_list.clear_widgets()
        members = list(self.wallet.family_members.keys())

        if not members:
            label = Label(text='Нет участников', font_size='18sp', color=(0.5, 0.5, 0.5, 1))
            self.members_list.add_widget(label)
        else:
            for member in members:
                btn = Button(text=member, size_hint_y=None, height=dp(50),
                             background_color=(0.2, 0.6, 0.8, 1))
                btn.bind(on_press=lambda instance, m=member: self.select_member(m))
                self.members_list.add_widget(btn)

    def select_member(self, member):
        self.selected_member = member
        # Подсветка выбранного участника
        for child in self.members_list.children:
            if child.text == member:
                child.background_color = (0.3, 0.7, 0.9, 1)
            else:
                child.background_color = (0.2, 0.6, 0.8, 1)

    def add_member(self, instance):
        name = self.member_input.text.strip()
        if name:
            if self.wallet.add_member(name):
                self.show_message('Успех', f'{name} добавлен(а) в семью!')
                self.member_input.text = ''
                self.update_members_list()
            else:
                self.show_message('Ошибка', f'{name} уже есть в списке!')
        else:
            self.show_message('Ошибка', 'Введите имя участника!')

    def remove_member(self, instance):
        if hasattr(self, 'selected_member'):
            if self.selected_member in self.wallet.family_members:
                self.wallet.remove_member(self.selected_member)
                self.show_message('Успех', f'{self.selected_member} удален(а)!')
                delattr(self, 'selected_member')
                self.update_members_list()
        else:
            self.show_message('Ошибка', 'Выберите участника для удаления!')

    def go_to_transactions(self, instance):
        self.manager.transition = SlideTransition(direction='left')
        self.manager.current = 'transactions'


class TransactionsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.wallet = App.get_running_app().wallet
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)

        # Заголовок
        title = Label(text='Транзакции', font_size='24sp', bold=True,
                      size_hint=(1, 0.1))
        layout.add_widget(title)

        # Форма добавления транзакции
        form_layout = GridLayout(cols=1, spacing=10, size_hint=(1, 0.4))

        # Выбор участника
        member_layout = BoxLayout(orientation='horizontal', spacing=10)
        member_layout.add_widget(Label(text='Участник:', size_hint=(0.4, 1)))
        self.member_spinner = Spinner(text='Выберите участника', size_hint=(0.6, 1))
        member_layout.add_widget(self.member_spinner)
        form_layout.add_widget(member_layout)

        # Тип транзакции
        type_layout = BoxLayout(orientation='horizontal', spacing=10)
        type_layout.add_widget(Label(text='Тип:', size_hint=(0.4, 1)))
        self.type_spinner = Spinner(text='Доход', values=('Доход', 'Расход'),
                                    size_hint=(0.6, 1))
        type_layout.add_widget(self.type_spinner)
        form_layout.add_widget(type_layout)

        # Сумма
        amount_layout = BoxLayout(orientation='horizontal', spacing=10)
        amount_layout.add_widget(Label(text='Сумма:', size_hint=(0.4, 1)))
        self.amount_input = TextInput(hint_text='0.00', input_filter='float',
                                      multiline=False, size_hint=(0.6, 1))
        amount_layout.add_widget(self.amount_input)
        form_layout.add_widget(amount_layout)

        # Описание
        desc_layout = BoxLayout(orientation='horizontal', spacing=10)
        desc_layout.add_widget(Label(text='Описание:', size_hint=(0.4, 1)))
        self.desc_input = TextInput(hint_text='Комментарий', multiline=False,
                                    size_hint=(0.6, 1))
        desc_layout.add_widget(self.desc_input)
        form_layout.add_widget(desc_layout)

        # Кнопка добавления
        add_btn = Button(text='Добавить транзакцию', background_color=(0.2, 0.8, 0.2, 1),
                         size_hint=(1, 0.3))
        add_btn.bind(on_press=self.add_transaction)
        form_layout.add_widget(add_btn)

        layout.add_widget(form_layout)

        # История транзакций
        history_layout = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.5))
        history_layout.add_widget(Label(text='История транзакций:', font_size='16sp'))

        scroll = ScrollView(size_hint=(1, 0.8))
        self.transactions_list = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.transactions_list.bind(minimum_height=self.transactions_list.setter('height'))
        scroll.add_widget(self.transactions_list)
        history_layout.add_widget(scroll)

        layout.add_widget(history_layout)

        # Навигационные кнопки
        nav_layout = BoxLayout(orientation='horizontal', spacing=10, size_hint=(1, 0.1))
        back_btn = Button(text='← Участники')
        back_btn.bind(on_press=self.go_to_members)
        stats_btn = Button(text='Статистика →')
        stats_btn.bind(on_press=self.go_to_stats)

        nav_layout.add_widget(back_btn)
        nav_layout.add_widget(stats_btn)
        layout.add_widget(nav_layout)

        self.add_widget(layout)
        self.update_member_spinner()
        Clock.schedule_once(self.update_transactions_list)

    def update_member_spinner(self):
        members = list(self.wallet.family_members.keys())
        self.member_spinner.values = members
        if members:
            self.member_spinner.text = members[0]
        else:
            self.member_spinner.text = 'Нет участников'

    def update_transactions_list(self, dt=None):
        self.transactions_list.clear_widgets()
        stats = self.wallet.get_statistics()

        all_transactions = []
        for member, data in stats['members'].items():
            for transaction in data['transactions']:
                all_transactions.append({
                    'member': member,
                    'transaction': transaction
                })

        # Сортировка по дате (новые сверху)
        all_transactions.sort(key=lambda x: x['transaction']['date'], reverse=True)

        if not all_transactions:
            label = Label(text='Нет транзакций', font_size='16sp',
                          color=(0.5, 0.5, 0.5, 1))
            self.transactions_list.add_widget(label)
        else:
            for item in all_transactions[:20]:  # Показываем последние 20 транзакций
                trans = item['transaction']
                color = (0.2, 0.8, 0.2, 1) if trans['type'] == 'Доход' else (0.8, 0.2, 0.2, 1)

                transaction_text = (f"{item['member']}: {trans['type']} {trans['amount']}₽\n"
                                    f"{trans['description']} - {trans['date']}")

                label = Label(text=transaction_text, font_size='14sp', color=color,
                              size_hint_y=None, height=dp(60), halign='left', valign='top')
                label.bind(size=label.setter('text_size'))
                self.transactions_list.add_widget(label)

    def add_transaction(self, instance):
        member = self.member_spinner.text
        trans_type = self.type_spinner.text
        amount_text = self.amount_input.text.strip()
        description = self.desc_input.text.strip()

        if member == 'Нет участников' or not member:
            self.show_message('Ошибка', 'Добавьте участников сначала!')
            return

        try:
            amount = float(amount_text)
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.show_message('Ошибка', 'Введите корректную сумму!')
            return

        if self.wallet.add_transaction(member, trans_type, amount, description):
            self.show_message('Успех', 'Транзакция добавлена!')
            self.amount_input.text = ''
            self.desc_input.text = ''
            self.update_transactions_list()
        else:
            self.show_message('Ошибка', 'Ошибка добавления транзакции!')

    def go_to_members(self, instance):
        self.manager.transition = SlideTransition(direction='right')
        self.manager.current = 'members'

    def go_to_stats(self, instance):
        self.manager.transition = SlideTransition(direction='left')
        self.manager.current = 'statistics'


class StatisticsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.wallet = App.get_running_app().wallet
        self.build_ui()

    def build_ui(self):
        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)

        # Заголовок
        title = Label(text='Статистика', font_size='24sp', bold=True,
                      size_hint=(1, 0.1))
        layout.add_widget(title)

        # Общая статистика
        total_layout = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.3))
        total_layout.add_widget(Label(text='Общая статистика:', font_size='18sp', bold=True))

        self.total_income_label = Label(text='Доходы: 0₽', font_size='16sp',
                                        color=(0.2, 0.8, 0.2, 1))
        self.total_expenses_label = Label(text='Расходы: 0₽', font_size='16sp',
                                          color=(0.8, 0.2, 0.2, 1))
        self.total_balance_label = Label(text='Баланс: 0₽', font_size='16sp',
                                         color=(0.2, 0.6, 0.9, 1))

        total_layout.add_widget(self.total_income_label)
        total_layout.add_widget(self.total_expenses_label)
        total_layout.add_widget(self.total_balance_label)

        layout.add_widget(total_layout)

        # Статистика по участникам
        members_layout = BoxLayout(orientation='vertical', spacing=10, size_hint=(1, 0.5))
        members_layout.add_widget(Label(text='По участникам:', font_size='18sp', bold=True))

        scroll = ScrollView(size_hint=(1, 0.9))
        self.members_stats_list = GridLayout(cols=1, spacing=10, size_hint_y=None)
        self.members_stats_list.bind(minimum_height=self.members_stats_list.setter('height'))
        scroll.add_widget(self.members_stats_list)
        members_layout.add_widget(scroll)

        layout.add_widget(members_layout)

        # Кнопка обновления и навигации
        nav_layout = BoxLayout(orientation='horizontal', spacing=10, size_hint=(1, 0.1))
        back_btn = Button(text='← Транзакции')
        back_btn.bind(on_press=self.go_to_transactions)
        refresh_btn = Button(text='Обновить', background_color=(0.9, 0.7, 0.2, 1))
        refresh_btn.bind(on_press=self.refresh_stats)

        nav_layout.add_widget(back_btn)
        nav_layout.add_widget(refresh_btn)
        layout.add_widget(nav_layout)

        self.add_widget(layout)
        self.refresh_stats()

    def refresh_stats(self, instance=None):
        stats = self.wallet.get_statistics()

        # Общая статистика
        self.total_income_label.text = f'Доходы: {stats["total_income"]}₽'
        self.total_expenses_label.text = f'Расходы: {stats["total_expenses"]}₽'

        balance_color = (0.2, 0.8, 0.2, 1) if stats["total_balance"] >= 0 else (0.8, 0.2, 0.2, 1)
        self.total_balance_label.text = f'Баланс: {stats["total_balance"]}₽'
        self.total_balance_label.color = balance_color

        # Статистика по участникам
        self.members_stats_list.clear_widgets()

        if not stats['members']:
            label = Label(text='Нет данных', font_size='16sp',
                          color=(0.5, 0.5, 0.5, 1))
            self.members_stats_list.add_widget(label)
        else:
            for member, data in stats['members'].items():
                member_card = BoxLayout(orientation='vertical', spacing=5,
                                        size_hint_y=None, height=dp(100))

                # Имя участника
                name_label = Label(text=member, font_size='18sp', bold=True,
                                   size_hint=(1, 0.4))
                member_card.add_widget(name_label)

                # Показатели
                indicators = GridLayout(cols=3, size_hint=(1, 0.6))

                income_label = Label(text=f'Доход:\n{data["income"]}₽',
                                     color=(0.2, 0.8, 0.2, 1))
                expenses_label = Label(text=f'Расход:\n{data["expenses"]}₽',
                                       color=(0.8, 0.2, 0.2, 1))
                balance_color = (0.2, 0.8, 0.2, 1) if data["balance"] >= 0 else (0.8, 0.2, 0.2, 1)
                balance_label = Label(text=f'Баланс:\n{data["balance"]}₽',
                                      color=balance_color)

                indicators.add_widget(income_label)
                indicators.add_widget(expenses_label)
                indicators.add_widget(balance_label)
                member_card.add_widget(indicators)

                self.members_stats_list.add_widget(member_card)

    def go_to_transactions(self, instance):
        self.manager.transition = SlideTransition(direction='right')
        self.manager.current = 'transactions'


class FamilyWalletApp(App):
    def build(self):
        self.wallet = FamilyWallet()
        self.title = 'Семейный калькулятор'

        # Создаем менеджер экранов
        sm = ScreenManager()

        # Добавляем экраны
        members_screen = MembersScreen(name='members')
        transactions_screen = TransactionsScreen(name='transactions')
        stats_screen = StatisticsScreen(name='statistics')

        sm.add_widget(members_screen)
        sm.add_widget(transactions_screen)
        sm.add_widget(stats_screen)

        return sm


if __name__ == '__main__':
    FamilyWalletApp().run()