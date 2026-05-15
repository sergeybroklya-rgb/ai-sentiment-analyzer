from transformers import pipeline
import pandas as pd
from tqdm import tqdm
import os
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

# ========== ФУНКЦИЯ ДЛЯ ЗАГРУЗКИ ОТЗЫВОВ ==========
def load_reviews(filename):
    """Загружает отзывы из файла с обработкой ошибок"""
    if not os.path.exists(filename):
        print(f"❌ Ошибка: Файл '{filename}' не найден!")
        return []
    
    try:
        with open(filename, 'r', encoding='utf-8') as file:
            reviews = []
            for line in file:
                line = line.strip()
                if line:  # пропускаем пустые строки
                    reviews.append(line)
        
        if len(reviews) == 0:
            print(f"⚠️ Внимание: Файл '{filename}' пуст!")
        
        return reviews
    except Exception as e:
        print(f"❌ Ошибка при чтении файла: {e}")
        return []

# ========== ФУНКЦИЯ ДЛЯ АНАЛИЗА ОТЗЫВОВ ==========
def analyze_reviews(reviews):
    """Анализирует список отзывов с прогресс-баром"""
    results = []
    stats = {'POSITIVE': 0, 'NEGATIVE': 0, 'NEUTRAL': 0}
    
    print("🔍 Анализируем отзывы...\n")
    
    for review in tqdm(reviews, desc="Прогресс", unit="отзыв"):
        try:
            result = analyzer(review)[0]
            label = result['label']
            score = result['score'] * 100
            
            stats[label] = stats.get(label, 0) + 1
            
            results.append({
                'Текст': review,
                'Тональность': labels_ru[label],
                'Метка': label,
                'Уверенность_%': round(score, 2)
            })
        except Exception as e:
            print(f"\n⚠️ Ошибка при анализе отзыва: {review[:50]}...")
            results.append({
                'Текст': review,
                'Тональность': '❌ ошибка',
                'Метка': 'ERROR',
                'Уверенность_%': 0
            })
    
    return results, stats

# ========== ФУНКЦИЯ ДЛЯ СОХРАНЕНИЯ В EXCEL ==========
def save_to_excel(results, stats, filename='report.xlsx'):
    """Сохраняет результаты в Excel-файл"""
    df = pd.DataFrame(results)
    
    # Создаем второй лист со статистикой
    stats_df = pd.DataFrame([
        ['Позитивные', stats['POSITIVE']],
        ['Негативные', stats['NEGATIVE']],
        ['Нейтральные', stats['NEUTRAL']],
        ['Всего', len(results)]
    ], columns=['Показатель', 'Количество'])
    
    # Сохраняем в Excel с двумя листами
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Отзывы', index=False)
        stats_df.to_excel(writer, sheet_name='Статистика', index=False)
    
    return filename

# ========== ФУНКЦИЯ ДЛЯ ВЫВОДА В КОНСОЛЬ ==========
def print_results(results, stats):
    """Красивый вывод результатов в консоль"""
    print("\n" + "=" * 70)
    print("📊 ИТОГОВАЯ СВОДКА")
    print("=" * 70)
    print(f"   👍 Позитивных:  {stats['POSITIVE']}")
    print(f"   👎 Негативных:  {stats['NEGATIVE']}")
    print(f"   😐 Нейтральных: {stats['NEUTRAL']}")
    print(f"   📋 Всего:        {len(results)}")
    
    # Вывод рекомендации
    print("\n💡 РЕКОМЕНДАЦИЯ:")
    if stats['NEGATIVE'] > stats['POSITIVE']:
        print("   ⚠️ Негативных отзывов больше позитивных!")
        print("   → Рекомендуется разобрать каждую жалобу.")
        print("   → Свяжитесь с недовольными клиентами.")
    elif stats['POSITIVE'] > stats['NEGATIVE']:
        print("   ✅ Позитивных отзывов больше!")
        print("   → Используйте лучшие отзывы для маркетинга.")
        print("   → Попросите довольных клиентов оставить отзывы на площадках.")
    else:
        print("   📝 Количество позитивных и негативных отзывов одинаково.")
        print("   → Обратите внимание на нейтральные отзывы — точки роста.")
    
    # Показываем негативные отзывы отдельно
    negative_reviews = [r for r in results if r['Метка'] == 'NEGATIVE']
    if negative_reviews:
        print("\n⚠️ НЕГАТИВНЫЕ ОТЗЫВЫ (требуют внимания):")
        for i, review in enumerate(negative_reviews[:3], 1):  # показываем первые 3
            print(f"   {i}. {review['Текст'][:60]}...")

# ========== ГЛАВНАЯ ПРОГРАММА ==========
def main():
    print("=" * 70)
    print("🤖 AI АНАЛИЗАТОР ТОНАЛЬНОСТИ ОТЗЫВОВ")
    print("=" * 70)
    
    # Запрашиваем имя файла
    filename = input("\n📁 Введите имя файла с отзывами (по умолчанию: reviews.txt): ").strip()
    if not filename:
        filename = 'reviews.txt'
    
    # Загружаем отзывы
    reviews = load_reviews(filename)
    if not reviews:
        print("❌ Нет отзывов для анализа. Завершение программы.")
        return
    
    print(f"\n✅ Загружено {len(reviews)} отзывов")
    
    # Анализируем
    results, stats = analyze_reviews(reviews)
    
    # Выводим результаты
    print_results(results, stats)
    
    # Спрашиваем про сохранение в Excel
    save_choice = input("\n💾 Сохранить результаты в Excel? (да/нет): ").strip().lower()
    if save_choice in ['да', 'yes', 'y', 'д']:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        excel_file = f"report_{timestamp}.xlsx"
        save_to_excel(results, stats, excel_file)
        print(f"✅ Отчёт сохранён в файл: {excel_file}")
    
    print("\n🎉 Анализ завершён!")

# Запускаем программу
if __name__ == "__main__":
    main()