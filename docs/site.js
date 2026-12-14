const languages = document.querySelectorAll('.languages button')
const texts = document.querySelectorAll('[data-de]')
const photos = document.querySelectorAll('.photos img')

for (const node of texts) node.dataset.en = node.textContent
for (const photo of photos) photo.dataset.original = photo.alt

function setLanguage(lang) {
  document.documentElement.lang = lang
  document.title = lang === 'de' ? 'Kirschen für Knödel · Kirschtal' : 'Cherries for Knödel · Kirschtal'
  for (const button of languages) button.setAttribute('aria-pressed', button.lang === lang)
  for (const node of texts) node.textContent = node.dataset[lang]
  for (const photo of photos) photo.alt = lang === 'de' ? photo.dataset.alt : photo.dataset.original
}

setLanguage(navigator.language.split('-')[0] === 'de' ? 'de' : 'en')
for (const button of languages) button.onclick = () => setLanguage(button.lang)

const choices = document.querySelectorAll('.choices button')
for (const choice of choices) {
  choice.onclick = () => {
    for (const button of choices) button.setAttribute('aria-pressed', button === choice)
    for (const photo of photos) photo.hidden = photo.id !== choice.getAttribute('aria-controls')
  }
}

// GitHub project Pages uses /<repository>/, local previews use the project's build directory.
const owner = location.hostname.match(/^([\w-]+)\.github\.io$/)?.[1]
const project = location.pathname.split('/')[1]
if (owner && project) {
  const repository = `https://github.com/${owner}/${project}`
  const source = document.querySelector('.source')
  source.href = repository
  source.textContent = 'GitHub'
  for (const file of document.querySelectorAll('.files a')) {
    const name = file.pathname.split('/').pop()
    file.href = `${repository}/releases/latest/download/${name}`
  }
}
