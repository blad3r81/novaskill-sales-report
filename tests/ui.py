"""Repeatable UI acceptance check. Needs Python Playwright and Chromium."""
import json,re,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(os.environ.get('BASE_URL','http://127.0.0.1:3001'),wait_until='networkidle');page.wait_for_timeout(800)
 expect(page.get_by_role('heading',name='Своя команда. Управляемый рост.')).to_be_visible()
 for month,warm,hot in [('Июнь','92','9'),('Июль','127','14'),('Август','176','18')]:
  page.get_by_role('button',name=month,exact=True).click();expect(page.locator('#warm-kpi')).to_have_text(warm);expect(page.locator('#hot-kpi')).to_have_text(hot)
  expect(page.get_by_role('button',name=month,exact=True)).to_have_attribute('aria-pressed','true')
 point=page.locator('[data-month="0"]');point.focus();page.keyboard.press('Enter');expect(page.locator('#warm-kpi')).to_have_text('92');expect(page.locator('[data-month="0"]')).to_be_focused()
 page.get_by_role('button',name='Горячие',exact=True).click();expect(page.locator('#paid-rate')).to_have_text('43%');expect(page.locator('#funnel-value-1')).to_have_text('82')
 page.get_by_role('button',name='Тёплые',exact=True).click();expect(page.locator('#paid-rate')).to_have_text('7%')
 # Adjusting native range with the keyboard changes actual capacity.
 slider=page.get_by_role('slider',name='Менеджеров в смене');slider.focus();page.keyboard.press('Home');expect(page.locator('#capacity-status')).to_have_text('Дефицит')
 for _ in range(6):page.keyboard.press('ArrowRight')
 expect(page.locator('#manager-count')).to_have_text('7');expect(page.locator('#capacity-status')).to_have_text('Баланс');expect(page.locator('#required-staff')).to_have_text('10')
 page.get_by_role('button',name='На одного менеджера больше').click();page.get_by_role('button',name='На одного менеджера больше').click();expect(page.locator('#capacity-status')).to_have_text('Резерв')
 page.get_by_label('График сотрудника',exact=True).select_option('6');expect(page.locator('#required-staff')).to_have_text('9');expect(page.locator('#staff-reserve')).to_have_text('11')
 page.get_by_label('Режим нагрузки',exact=True).select_option('peak');expect(page.locator('#required-shift')).to_have_text('27');expect(page.locator('#capacity-status')).to_have_text('Дефицит')
 page.get_by_label('График сотрудника',exact=True).select_option('5');expect(page.locator('#required-staff')).to_have_text('38');expect(page.locator('#staff-reserve')).to_have_text('46')
 page.get_by_label('Кадровый резерв',exact=True).select_option('30');expect(page.locator('#staff-reserve')).to_have_text('50')
 page.get_by_role('button',name='Сбросить сценарий').click();expect(page.locator('#manager-count')).to_have_text('7');expect(page.locator('#warm-kpi')).to_have_text('176');expect(page.locator('#staff-reserve')).to_have_text('12')
 page.get_by_text('Как устроен расчёт',exact=False).first.click();expect(page.locator('.methodology')).to_have_attribute('open','');expect(page.locator('.methodology')).to_contain_text('49 выходов')
 page.locator('.activity-details summary').click();expect(page.locator('.activity-grid')).to_contain_text('128 мин');expect(page.locator('.activity-grid')).to_contain_text('6,2 ч')
 # Both entry buttons open the same real recommendation, Escape restores focus.
 for button in page.get_by_role('button',name='Показать рекомендацию',exact=False).all():
  button.click();expect(page.get_by_role('dialog')).to_be_visible();page.keyboard.press('Escape');expect(button).to_be_focused()
 page.get_by_role('button',name='Показать рекомендацию',exact=False).first.click();page.get_by_role('button',name='Проверить расчёт команды').click();expect(page.get_by_role('dialog')).not_to_be_visible()
 for width in [360,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':900});page.wait_for_timeout(100)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
  assert page.locator('button:visible').evaluate_all('els=>els.every(e=>e.getBoundingClientRect().width>0)')
 page.set_viewport_size({'width':1440,'height':1000});page.evaluate('scrollTo(0,0)');page.screenshot(path=str(ROOT/'docs/screenshots/desktop.png'),full_page=True)
 page.get_by_role('button',name='Показать рекомендацию',exact=False).first.click();page.get_by_role('dialog').screenshot(path=str(ROOT/'docs/screenshots/recommendation.png'));page.keyboard.press('Escape')
 page.locator('.activity-details summary').click();page.locator('.methodology summary').click()
 page.set_viewport_size({'width':360,'height':800});page.evaluate('scrollTo(0,0)');page.wait_for_timeout(200);page.screenshot(path=str(ROOT/'docs/screenshots/mobile.png'),full_page=True)
 page.emulate_media(reduced_motion='reduce');assert page.locator('.hero-grid > div').evaluate('el=>getComputedStyle(el).animationName')=='none'
 assert not re.search(r'(?:linear|radial|conic)-gradient', (ROOT/'public/styles.css').read_text())
 assert not errors,errors
 print(json.dumps({'passed':True,'page_errors':errors,'widths':[360,390,768,1024,1440],'checks':'periods, keyboard chart, both funnels, range keyboard, capacity states, schedules, reserve, peaks, reset, details, real dialogs and focus, mobile layout, reduced motion'},ensure_ascii=False));b.close()
