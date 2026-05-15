from transformers import pipeline
import pandas as pd
import pdfplumber
import os
from tqdm import tqdm
from datetime import datetime

print("📦 Загружаем модель...")
analyzer = pipeline(
    "sentiment-analysis",
    model="blanchefort/rubert-base-cased-sentiment"
)
print("✅ Модель загружена!\n")

labels_ru = {
    'POSITIVE': '😊 позитивный',
    'NEGATIVE': '😠 негативный',
    'NEUTRAL': '😐 нейтральный'
}

# ========== ФУНКЦИЯ ДЛЯ СОЗДАНИЯ ПРИМЕРНЫХ TXT ФАЙЛОВ ==========
def create_sample_txt_files(folder_path):
    """Создаёт примерные TXT-файлы для тестирования"""
    
    sample_texts = [
        {
            "filename": "positive_review.txt",
            "text": "Отличная работа! Компания выполнила все обязательства в срок. Качество услуг на высшем уровне. Персонал вежливый и профессиональный. Обязательно обратимся снова и рекомендую всем коллегам. Спасибо за отличный сервис!"
        },
        {
            "filename": "negative_complaint.txt",
            "text": "Крайне недоволен работой. Сроки сорваны на две недели. Менеджеры не отвечают на звонки. Документы оформлены с ошибками. Качество услуг оставляет желать лучшего. Настоятельно не рекомендую эту компанию. Требую вернуть деньги!"
        },
        {
            "filename": "neutral_report.txt",
            "text": "Акт выполненных работ №45-А от 15 мая 2026 года. Сумма договора: 150 000 рублей. Работы приняты без замечаний. Стороны претензий друг к другу не имеют. Подписи: Иванов И.И., Петров П.П."
        },
        {
            "filename": "another_positive.txt",
            "text": "Хочу поблагодарить всю команду за профессионализм. Всё сделано быстро и качественно. Отдельное спасибо менеджеру Анне за внимательное отношение. Будем сотрудничать на постоянной основе!"
        }
    ]
    
    created_files = []
    for sample in sample_texts:
        filepath = os.path.join(folder_path, sample["filename"])
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(sample["text"])
        created_files.append(sample["filename"])
    
    return created_files

# ========== ФУНКЦИЯ ДЛЯ ИЗВЛЕЧЕНИЯ ТЕКСТА ИЗ PDF ==========
def extract_text_from_pdf(pdf_path):
    """Извлекает текст из PDF-файла с помощью pdfplumber"""
    try:
        text = ""
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
        return text.strip()
    except Exception as e:
        return ""

# ========== ФУНКЦИЯ ДЛЯ ЧТЕНИЯ TXT ФАЙЛА ==========
def extract_text_from_txt(txt_path):
    """Читает текст из TXT-файла"""
    try:
        with open(txt_path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception as e:
        return ""

# ========== ФУНКЦИЯ ДЛЯ ПОИСКА ФАЙЛОВ ==========
def find_files(folder_path, extensions):
    """Находит файлы с указанными расширениями в папке"""
    files = []
    if not os.path.exists(folder_path):
        return files
    
    for file in os.listdir(folder_path):
        if any(file.lower().endswith(ext) for ext in extensions):
            files.append(os.path.join(folder_path, file))
    return files

# ========== ФУНКЦИЯ ДЛЯ АНАЛИЗА ФАЙЛОВ ==========
def analyze_files(files):
    """Анализирует все файлы (PDF и TXT)"""
    results = []
    stats = {'POSITIVE': 0, 'NEGATIVE': 0, 'NEUTRAL': 0, 'ERROR': 0}
    
    print(f"🔍 Найдено {len(files)} файлов")
    print("📖 Извлекаем текст и анализируем...\n")
    
    for file_path in tqdm(files, desc="Прогресс", unit="файл"):
        filename = os.path.basename(file_path)
        
        # Извлекаем текст в зависимости от расширения
        if filename.lower().endswith('.pdf'):
            text = extract_text_from_pdf(file_path)
        else:
            text = extract_text_from_txt(file_path)
        
        if not text or len(text) < 10:
            results.append({
                'Файл': filename,
                'Текст_начало': "⚠️ Не удалось извлечь текст",
                'Тональность': '❌ ошибка',
                'Метка': 'ERROR',
                'Уверенность_%': 0,
                'Длина_текста': len(text)
            })
            stats['ERROR'] += 1
            continue
        
        # Анализируем тональность
        text_for_analysis = text[:512]
        
        try:
            result = analyzer(text_for_analysis)[0]
            label = result['label']
            score = result['score'] * 100
            
            stats[label] = stats.get(label, 0) + 1
            
            results.append({
                'Файл': filename,
                'Текст_начало': text_for_analysis[:150] + "..." if len(text_for_analysis) > 150 else text_for_analysis,
                'Тональность': labels_ru[label],
                'Метка': label,
                'Уверенность_%': round(score, 2),
                'Длина_текста': len(text),
                'Тип_файла': 'PDF' if filename.lower().endswith('.pdf') else 'TXT'
            })
        except Exception as e:
            results.append({
                'Файл': filename,
                'Текст_начало': text[:150] + "...",
                'Тональность': '❌ ошибка',
                'Метка': 'ERROR',
                'Уверенность_%': 0,
                'Длина_текста': len(text),
                'Тип_файла': 'PDF' if filename.lower().endswith('.pdf') else 'TXT'
            })
            stats['ERROR'] += 1
    
    return results, stats

# ========== ФУНКЦИЯ ДЛЯ СОХРАНЕНИЯ В EXCEL ==========
def save_to_excel(results, stats, folder_path, filename='report.xlsx'):
    """Сохраняет результаты в Excel"""
    df = pd.DataFrame(results)
    
    stats_df = pd.DataFrame([
        ['📁 Исходная папка', folder_path],
        ['📄 Всего файлов', len(results)],
        ['', ''],
        ['👍 Позитивные', stats['POSITIVE']],
        ['👎 Негативные', stats['NEGATIVE']],
        ['😐 Нейтральные', stats['NEUTRAL']],
        ['❌ Ошибки', stats['ERROR']],
    ], columns=['Показатель', 'Значение'])
    
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Анализ', index=False)
        stats_df.to_excel(writer, sheet_name='Статистика', index=False)
    
    return filename

# ========== ОСНОВНАЯ ПРОГРАММА ==========
def main():
    print("=" * 70)
    print("📄 AI АНАЛИЗАТОР ДОКУМЕНТОВ (TXT и PDF)")
    print("=" * 70)
    
    # Запрашиваем папку
    folder = input("\n📁 Введите путь к папке с файлами (по умолчанию: ./documents): ").strip()
    if not folder:
        folder = "./documents"
    
    # Создаём папку (если её нет)
    if not os.path.exists(folder):
        os.makedirs(folder)
        print(f"✅ Создана папка: {folder}")
    
    # Ищем файлы (TXT и PDF)
    files = find_files(folder, ['.txt', '.pdf'])
    
    # Если файлов нет, создаём примерные TXT
    if not files:
        print(f"\n⚠️ В папке '{folder}' нет файлов!")
        create_samples = input("📝 Создать примерные TXT-файлы для тестирования? (да/нет): ").strip().lower()
        
        if create_samples in ['да', 'yes', 'y', 'д']:
            print("\n📄 Создаю примерные TXT-файлы...")
            created = create_sample_txt_files(folder)
            print(f"✅ Создано {len(created)} TXT-файлов:")
            for f in created:
                print(f"   → {f}")
            files = find_files(folder, ['.txt', '.pdf'])
        else:
            print("📌 Поместите файлы (TXT или PDF) в папку и запустите программу снова.")
            return
    
    if not files:
        print("❌ Нет файлов для анализа. Завершение программы.")
        return
    
    # Анализируем
    results, stats = analyze_files(files)
    
    # Выводим результаты
    print("\n" + "=" * 70)
    print("📊 РЕЗУЛЬТАТЫ АНАЛИЗА")
    print("=" * 70)
    print(f"   👍 Позитивных документов: {stats['POSITIVE']}")
    print(f"   👎 Негативных документов: {stats['NEGATIVE']}")
    print(f"   😐 Нейтральных документов: {stats['NEUTRAL']}")
    print(f"   ❌ Ошибок: {stats['ERROR']}")
    
    # ДЕТАЛИ ПО КАЖДОМУ ФАЙЛУ
    print("\n" + "=" * 70)
    print("📋 ДЕТАЛИ ПО КАЖДОМУ ФАЙЛУ:")
    print("=" * 70)
    
    for r in results:
        print(f"\n📄 {r['Файл']} ({r['Тип_файла']})")
        print(f"   🎭 Тональность: {r['Тональность']}")
        print(f"   📊 Уверенность: {r['Уверенность_%']}%")
        if r['Текст_начало'] and not r['Текст_начало'].startswith("⚠️"):
            print(f"   📝 Текст: {r['Текст_начало'][:100]}...")
    
    # Показываем негативные документы
    negative_docs = [r for r in results if r['Метка'] == 'NEGATIVE']
    if negative_docs:
        print("\n" + "=" * 70)
        print("⚠️ НЕГАТИВНЫЕ ДОКУМЕНТЫ (ТРЕБУЮТ ВНИМАНИЯ):")
        print("=" * 70)
        for doc in negative_docs:
            print(f"\n   🔴 {doc['Файл']}")
            print(f"      {doc['Текст_начало'][:100]}...")
    elif stats['NEGATIVE'] == 0 and stats['POSITIVE'] > 0:
        print("\n✅ Отлично! Негативных документов не найдено!")
    
    # Сохраняем в Excel
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    excel_file = f"analysis_{timestamp}.xlsx"
    save_to_excel(results, stats, folder, excel_file)
    print(f"\n✅ Отчёт сохранён в файл: {excel_file}")
    
    print(f"📁 Файлы находятся в: {os.path.abspath(folder)}")
    print("\n🎉 Анализ завершён!")

# Запускаем программу
if __name__ == "__main__":
    main()