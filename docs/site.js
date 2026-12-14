const languages = document.querySelectorAll('.languages button')
const texts = document.querySelectorAll('[data-de]')
const photos = document.querySelectorAll('.photos img')

for (const node of texts) node.dataset.en = node.textContent
for (const photo of photos) photo.dataset.original = photo.alt

function setLanguage(lang) {
  document.documentElement.lang = lang
  for (const button of languages) button.setAttribute('aria-pressed', button.lang === lang)
  for (const node of texts) node.textContent = node.dataset[lang]
  for (const photo of photos) photo.alt = lang === 'de' ? photo.dataset.alt : photo.dataset.original
  for (const section of document.querySelectorAll('main [lang]')) section.hidden = section.lang !== lang
  for (const link of document.querySelectorAll('a[data-page]')) link.search = '?lang=' + lang
}

const requested = new URLSearchParams(location.search).get('lang')
const preferred = requested === 'de' || requested === 'en' ? requested : navigator.language.split('-')[0]
setLanguage(preferred === 'de' ? 'de' : 'en')
for (const button of languages) button.onclick = () => setLanguage(button.lang)

const choices = document.querySelectorAll('.choices button')
for (const choice of choices) {
  choice.onclick = () => {
    for (const button of choices) button.setAttribute('aria-pressed', button === choice)
    for (const photo of photos) photo.hidden = photo.id !== choice.getAttribute('aria-controls')
  }
}

// Local previews use the exports next to docs/. Public links also work without JavaScript.
if (location.protocol === 'file:' || ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) {
  for (const file of document.querySelectorAll('.files a')) {
    file.href = '../build/' + file.pathname.split('/').pop()
  }
}
