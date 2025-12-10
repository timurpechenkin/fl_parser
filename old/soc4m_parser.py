# Задача 7. Сайт https://www.soc4m.ru/index.php/soc4m/issue/archive
import requests, pandas, sys
from bs4 import BeautifulSoup


request_params = {
    "Cookie": "__ddg1_=zZ3GbvpqTLf1ofJy4QaP; PHPSESSID=fcdde9f164629f95c2b8dead6cd19c41; new_pf0=1; new_pf10=1; hidetopprjlenta=0; _ym_uid=1757608154535286016; _ym_d=1757608154; _ym_isad=2; __ddg9_=5.129.209.36; XSRF-TOKEN=Q8O42mf9eiWOOM9cLZWF0FuK1nQI1udmQfMtoP1Q; _ym_visorc=w; __ddg8_=IEabYcLd4oCZTY5r; __ddg10_=1757622123",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
}
url = f"https://www.soc4m.ru/index.php/soc4m/issue/archive"
arhive_response = requests.get(url, headers=request_params)
arhive_text = arhive_response.text
arhive_soup = BeautifulSoup(arhive_text, "html.parser")

# Ссылка на текст из первого выпуска
issue_href = ''

# Перебор всех выпусков на странице и получение ссылки на первый из них
issues_tag = arhive_soup.find('ul', attrs={'class': 'issues_archive'})
if issues_tag:
    issue_tags = issues_tag.find_all('li')
else:
    sys.exit("Данные о выпусках не найдены")
for tag in issue_tags:
    href_tag = tag.find('a')
    if(href_tag):
        href = href_tag.get('href')
        if(href):
            issue_href = href
            break

# Если не найдена ссылка на первый выпуск, завершаем выполнение с сообщением об ошибке
if(issue_href == ''):
    sys.exit("Ссылка на первый выпуск не найдена")
print(issue_href)

# Создание пустого датафрейма для дальнейшего использования
issue_df=pandas.DataFrame()

# Обращение к странице первого выпуска
issue_response = requests.get(issue_href, headers=request_params)
issue_text = issue_response.text
issue_soup = BeautifulSoup(issue_text, "html.parser")

# Получение ссылки на DOI
doi_tag = issue_soup.find('div', class_='doi')
if doi_tag:
    a_tag = doi_tag.find('a')
    if a_tag:
        doi_href = a_tag.get('href')
        issue_df.loc[issue_href, 'DOI'] = doi_href
else:
    print("DOI не найден")
    issue_df.loc[issue_href, 'DOI'] = ''

issue_df