# Импортирую используемые в дальнейшем библиотеки
import requests, pandas, re, time, traceback, datetime
from bs4 import BeautifulSoup


# Основная функция отвечающая за парсинг html
def pars_fl():
    # Задержка перед обращением к старнице
    pause = 0.3
    # Так как сайт выдает статус ответа 403 при запросе без заголовков, добавляем в запрос request_params
    request_params = {
        "Cookie": "__ddg1_=zZ3GbvpqTLf1ofJy4QaP; PHPSESSID=fcdde9f164629f95c2b8dead6cd19c41; new_pf0=1; new_pf10=1; hidetopprjlenta=0; _ym_uid=1757608154535286016; _ym_d=1757608154; _ym_isad=2; __ddg9_=5.129.209.36; XSRF-TOKEN=Q8O42mf9eiWOOM9cLZWF0FuK1nQI1udmQfMtoP1Q; _ym_visorc=w; __ddg8_=IEabYcLd4oCZTY5r; __ddg10_=1757622123",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
    }
    # Создаю объект DataFrame, в который буду записывать результаты парсинга страниц
    df = pandas.DataFrame()
    pageIsNotEmpty = True
    page = 1  # Счетчик страниц
    # Внутри цикла перебираю все страницы со списком конкурсов с сайта.
    # Извлекаю url конкурса, закреп конкурса, срочность конкурса, цвет конкурса
    while pageIsNotEmpty:
        print("Страница №", page, "списка конкурсов")
        url_smmr = f"https://www.fl.ru/konkurs/?page={page}#/"
        response_page = requests.get(url_smmr, headers=request_params)
        pageIsNotEmpty = process_page_data(df, response_page.text)
        page += 1
        time.sleep(pause)

    # Перебираю все индексы, которые были записаны в df в прошлом цикле.
    # Для каждого индекса делаю запрос к странице конкурса и извлекаю из неё данные (Задания 1 и 2)
    # Для кажого индекса получаю url создателя конкурса, делаю запрос к странице содателя, извлекаю данные (Задание 3)
    # Все данные записываю в df
    for url_project in df.index:
        response_project = requests.get(url_project, headers=request_params)
        process_project_data(df, url_project, response_project.text)
        url_user = df.loc[url_project, "URL заказчика"]
        response_user = requests.get(url_user, headers=request_params)
        process_user_data(df, url_project, response_user.text)

        print(f"Успех {url_project}")
        time.sleep(pause)
    print("Парсинг данных завершён")
    return df


# Обрабатываю данные со страницы со списком проектов
def process_page_data(df, page_text):
    page_soup = BeautifulSoup(page_text, "html.parser")
    project_lists = page_soup.find_all("div", attrs={"id": "projects-list"})
    # Если список project_lists пустой, значит конкурсы закончились - возвращаем False, иначе пытаемся извлечь данные о конкурсах
    if project_lists != []:
        # Получаю список html блоков, в которых может быть ссылка на конкурс и нужная информация
        blockS = str(project_lists[0].find_all("div", attrs={"class": "b-post"})).split(
            "b-post "
        )
        # Перебираем все полученные блоки, для каждого пытаемся извлечь ссылку на конкурс
        iteration = 0
        for block in blockS:
            iteration += 1
            # Из блока извлекаю список сылок на конкурс. Если ссылок не будет, то далее возникнет исключение.
            projects = re.findall(r"/projects/\d+", block)
            try:
                # Пробуем извлечь данные из первого элемента в projects и записать информацию в df
                url_prjct = "https://www.fl.ru" + projects[0]
                df.loc[url_prjct, "Закреп конкурса"] = "post__pin" in block
                df.loc[url_prjct, "Срочность конкурса"] = "urgently-1.png" in block
                df.loc[url_prjct, "Цвет конкурса"] = "b-post_bg_ffffd4" in block
                print("Итерация ", iteration, " прошла успешно")
            except Exception as exc:
                traceback.print_exc()
                print("Ошибка в итерации ", iteration)
                print("Projects size = ", len(projects))
                print("Block = ", block)
        return True
    else:
        return False


# Обрабатываю данные со страницы проекта (Задания 1 и 2)
def process_project_data(df, url_project, project_text):
    soup_project = BeautifulSoup(
        project_text, "html.parser"
    )  # Создаю объект для анализа текста ответа

    # Выделяю название конкурса и блок с датой и заказчиком из текста ответа при помощи BeautifulSoup.
    # Беру первый элемент, получаю текст и удаляю лишние символы с концов.
    # Результат сохраняю в переменные header и name_date
    header = (
        soup_project.find_all(
            "h1", attrs={"class": "text-1 d-flex align-items-center"}
        )[0]
        .get_text()
        .strip()
    )
    name_date = (
        soup_project.find_all("div", attrs={"class": "d-lg-flex align-items-center"})[0]
        .get_text()
        .strip()
    )
    # Обрабатываю объект name_date, убираю лишние пробелы. Поскольку в name_date также было много ентеров, был использован цикл для их удаления.
    while "  " in name_date:
        name_date = name_date.replace("  ", " ")
    while "\n" in name_date:
        name_date = name_date.replace("\n", "")
    # Разделяю name_date на список.
    name_date_list = name_date.split("[")
    name = name_date_list[0]  # Первый элемент списка сохраняю в name.
    # У второго элемента списка удаляю символы по концам.
    # Затем разделяю второй элемент через пробел. Сохраняю первый из получившихся в переменную date.
    date = name_date_list[1].strip().split(" ")[0]

    # Выделяю блок бюджета из текста овета при помощи BeautifulSoup.
    # Беру первый элемент. Нахожу блок span врнутри. Получаю текст и удаляю пробелы с концов.
    # Расщепляю строку по неразделяемым пробелам ("\xa0").
    budget_list = (
        soup_project.find_all("div", attrs={"id": "budget_block"})[0]
        .find("span")
        .get_text()
        .strip()
        .split("\xa0")
    )

    # Чтобы учесть разную встречаемость неразрывных пробелов в блоке span, использую следующий цикл.
    # Но сначала считаю количество неразрывных пробелов и сохраняю результат в k.
    k = len(budget_list)
    # И создаю объект - пустую строку budget_num, чтобы прибавлять к ней элементы списка бюджета.
    budget_num = ""
    # Чтобы не прибавлять последний элемент ("руб") к цифрам бюджета (25000), делаю цикл для количества пробелов минус один последний элемент.
    for j in range(k - 1):
        budget_num += budget_list[j]

    df.loc[url_project, "Название конкурса"] = header
    df.loc[url_project, "Заказчик конкурса"] = name
    df.loc[url_project, "Дата регистрации конкурса"] = date
    df.loc[url_project, "Бюджет"] = int(
        budget_num
    )  # Меня тип переменной для работы с целыми числами.

    # Часть 2
    # 1.Описание конкурса
    # Приступаю к парсингу интересующих переменных
    # Нахожу в выгруженном HTML-коде релевантный тег 'div' и ограничиваю через него область поиска
    # Беру первый элемент из списка
    # Достаю искомый текст с описанием конкурса и технические символы по краям
    # Результат записываю в новый объект и проверяю вывод
    description = (
        soup_project.find_all("div", attrs={"class": "text-5 text-dark"})[0]
        .get_text()
        .strip()
    )
    # Заменяю неразрывные пробелы
    description = description.replace("\xa0", "")
    # В цикле удаляю из описания конкурса двойные пробелы
    while "  " in description:
        description = description.replace("  ", " ")
    # В датафрейм добавляю колонку с описанием конкурса и само описание
    df.loc[url_project, "Описание конкурса"] = description

    # 2.Раздел
    # Добавляю колонку раздела: через BeautifulSoup нахожу нужную область по тегу и класссу, беру первый элемент из списка и достаю текст
    df.loc[url_project, "Раздел"] = soup_project.find_all(
        "div", attrs={"class": "text-5 mt-8"}
    )[0].get_text()

    # 3.Участники
    # В датафрейм добавляю колонки "Участники", "Кандидаты" и "В бане".
    # Через BeautifulSoup нахожу нужную область по тегу и класссу, беру первый элемент из списка.
    # Внтури него провожу повторный поиск по тегу span и id. Из полученного объекта извлекаю текст и конвертирую в целочисленный тип
    df.loc[url_project, "Участники"] = int(
        soup_project.find_all("div", attrs={"class": "contest-ib contest-party"})[0]
        .find("span", attrs={"id": "stat-freelancers"})
        .get_text()
    )
    df.loc[url_project, "Кандидаты"] = int(
        soup_project.find_all("div", attrs={"class": "contest-ib contest-party"})[0]
        .find("span", attrs={"id": "stat-candidates"})
        .get_text()
    )
    df.loc[url_project, "В бане"] = int(
        soup_project.find_all("div", attrs={"class": "contest-ib contest-party"})[0]
        .find("span", attrs={"id": "stat-banned"})
        .get_text()
    )

    # 4.Дата завершения приема заявок
    # В датафрейм добавляю колонку "Дата завершения приёма заявок".
    # Через BeautifulSoup нахожу нужную область по тегу и класссу, беру первый элемент из списка.
    # Ищу внутри области по тегу "p", беру первый элемент из списка найденных, извлекаю его текст, разделяю текст на список по строке "до", беру второй элемент из списка
    df.loc[url_project, "Дата завершения приёма заявок"] = (
        soup_project.find_all("div", attrs={"class": "contest-period-in"})[0]
        .find_all("p")[0]
        .get_text()
        .split("до ")[1]
    )

    # 5.Комментарии
    # В датафрейм добавляю колонку "Число комментариев".
    # Через BeautifulSoup нахожу нужную область по тегу, беру первый элемент из списка.
    # Ищу внутри области по тегу "span", извлекаю его текст
    comments_arr = soup_project.find_all("strong")
    if(len( comments_arr)>0):
        df.loc[url_project, "Число комментариев"] = int(
            comments_arr[0].find("span").get_text()
        )
    else:
        df.loc[url_project, "Число комментариев"] = 0

    # В датафрейм добавляю колонку "Тексты комментариев".
    # Через BeautifulSoup нахожу нужную область по тегу, беру первый элемент из списка, извлекаю текст
    comments_texts_arr = soup_project.find_all(
        "ul", attrs={"class": "coments-list"}
    )
    if(len(comments_arr)>0):
        df.loc[url_project, "Тексты комментариев"] = comments_texts_arr[0].get_text()
    else:
        df.loc[url_project, "Тексты комментариев"] = ""

    # Перебираю все блоки html-текста с тегом "а".
    # Находим блок, в котором есть "/users" и имя совпадает с именем заказчика конкурса.
    # После этого останавливаем цикл.
    for block in soup_project.find_all("a"):
        if ("/users" in str(block)) & (
            df.loc[url_project, "Заказчик конкурса"] in str(block)
        ):
            break
    # В датафрейм добавляю колонку "URL заказчика". Конкатинируем её из адреса сайта и ссылки в найденном блоке

    url_user = "https://www.fl.ru" + block.get("href")
    df.loc[url_project, "URL заказчика"] = url_user


# Обрабатываем данные со страницы пользователя (Задание 3)
def process_user_data(df, url_project, user_text):
    soup_user = BeautifulSoup(user_text, "html.parser")

    # Создаю новые столбцы и кладу в них результаты логических выражений - поиска строк в тексте ответа
    df.loc[url_project, "Платный аккаунт"] = "Платный аккаунт" in user_text
    df.loc[url_project, "Безопасная сделка"] = "Безопасная сделка" in user_text
    df.loc[url_project, "Телефон подтвержден"] = "Телефон подтвержден" in user_text
    df.loc[url_project, "Email подтверждён"] = "Email подтверждён" in user_text
    df.loc[url_project, "Данные юридического лица/ИП проверены"] = (
        "Данные юридического лица/ИП проверены" in user_text
    )
    # Чтобы сделать код универсальным в отношении других страниц, использую цикл с итератером вместо обращения по индексу
    # В цикле проверяю наличие в тексте ответа подстроки "На сайте". Если она есть, то прерываю цикл
    for block in soup_user.find_all("td", attrs={"class": "b-layout__td"}):
        if "На сайте " in block.get_text():
            break

    # Выполняю поиск по регулярному выражению.
    # В all_exp кладу первый элемент списка и удаляю лишнюю табуляцию
    # В mounth_exp и year_exp также сохраняю список строк соответсвующих шаблону
    all_exp = re.findall(r"На сайте .+\t", block.get_text())[0].strip()
    month_exp = re.findall(r"\d+ месяц", block.get_text())
    year_exp = re.findall(r"\d+ [лг]+", block.get_text())

    # Определяю количество лет и месяцев опыта
    # Если строка all_exp равна "На сайте меньше месяца", то в колонках "Лет на сайте" и "Месяцев на сайте" указываю 0
    # В противном случае:
    # Если список year_exp не пустой, то беру первый элемент, делю его по пробелу, первый элемент из полученного списка записываю в колонку "Лет на сайте"
    # В противном случае записываю в колонку "Лет на сайте" 0
    # Если список mounth_exp не пустой, то беру первый элемент, делю его по пробелу, первый элемент из полученного списка записываю в колонку "Месяцев на сайте"
    # В противном случае записываю в колонку "Лет на сайте" 0
    if all_exp == "На сайте меньше месяца":
        df.loc[url_project, "Лет на сайте"] = 0
        df.loc[url_project, "Месяцев на сайте"] = 0
    else:
        if year_exp != []:
            df.loc[url_project, "Лет на сайте"] = year_exp[0].split(" ")[0]
        else:
            df.loc[url_project, "Лет на сайте"] = 0
        if month_exp != []:
            df.loc[url_project, "Месяцев на сайте"] = month_exp[0].split(" ")[0]
        else:
            df.loc[url_project, "Месяцев на сайте"] = 0

    # Нахожу тег, в тексте котоого есть подстроки "Рейтинг" и "Отзыв", с помощью итерации по списку
    for block in soup_user.find_all("td", attrs={"class": "b-layout__td"}):
        if ("Рейтинг" in block.get_text()) & ("Отзывы" in block.get_text()):
            break
    # Заменяю технические сиволы на пробелы
    block = re.sub(r"\s+", r" ", block.get_text().strip())
    # Заменяю двойные пробелы на одинарные
    block = re.sub(r"[  ]+", r" ", block)

    # Если в первой найденной по шаблону подстроке нет пробела после слова "Рейтинг", то добавляем его
    (
        block
        if " " in re.findall(r"Рейтинг *\d*\.*\d+", block)[0]
        else block.replace("Рейтинг", "Рейтинг ")
    )
    # Если в объекте block есть подстрока "Рейтинг", то:
    # Берём первое совпадение по шаблону, разделяем по пробелу, получаем последний элемент списка, приводим его к числу с плавающей точкой и записываем его в колонку "Рейтинг"
    # В противном случае записываем в колонку "Рейтинг" 0
    df.loc[url_project, "Рейтинг"] = (
        (float(re.findall(r"Рейтинг *\d*\.*\d+", block)[0].split(" ")[-1]))
        if "Рейтинг" in block
        else 0
    )

    # Если в объекте block есть подстрока "Безопасные сделки", то:
    # Берём первое совпадение по шаблону, разделяем по пробелу, получаем последний элемент списка приводим его к целочисленному типу и записываем его в колонку "Безопасные сделки"
    # В противном случае записываем в колонку "Безопасные сделки" 0
    df.loc[url_project, "Безопасные сделки"] = (
        int(re.findall(r"Безопасные сделки \d+", block)[0].split(" ")[-1])
        if "Безопасные сделки" in block
        else 0
    )
    # Если в объекте block есть подстрока "Выбран", то:
    # берём первое совпадение по шаблону, разделяем по пробелу, получаем последний элемент списка приводим его к целочисленному типу и записываем его в колонку "Выбран[а] исполнителем"
    # в противном случае записываем в колонку "Выбран[а] исполнителем" 0
    df.loc[url_project, "Выбран[а] исполнителем"] = (
        int(re.findall(r"Выбран[а] исполнителем \d+", block)[0].split(" ")[-1])
        if "Выбран" in block
        else 0
    )
    # Если в объекте block есть подстрока "Отзывы", то:
    # Берём первое совпадение по шаблону, разделяем по пробелу, получаем последний элемент списка приводим его к целочисленному типу и записываем его в колонку "Отзывы+"
    # В противном случае записываем в колонку "Отзывы+" 0
    df.loc[url_project, "Отзывы+"] = (
        int(re.findall(r"Отзывы \+ \d+", block)[0].split(" ")[-1])
        if "Отзывы" in block
        else 0
    )
    # Если в объекте block есть подстрока "Отзывы", то:
    # Берём первое совпадение по шаблону, разделяем по пробелу, получаем последний элемент списка приводим его к целочисленному типу и записываем его в колонку "Отзывы-"
    # В противном случае записываем в колонку "Отзывы-" 0
    df.loc[url_project, "Отзывы-"] = (
        int(re.findall(r"- \d+", block)[0].split(" ")[-1]) if "Отзывы" in block else 0
    )
    today = datetime.date.today().strftime("%Y%m%d")
    df.loc[url_project, "Дата обращения"] = today


df = pars_fl()
df.to_excel("Полные данные о конкурсах.xlsx")
