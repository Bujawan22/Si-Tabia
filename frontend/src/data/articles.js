import articleData from './articles.json'
import bacterialLeafSpotCover from '../assets/articles/photo-bacterial-leaf-spot.webp'
import cayennePlantCover from '../assets/articles/photo-cayenne-plant.webp'
import capsicumFruitCover from '../assets/articles/photo-capsicum-fruit.webp'
import pepperSeedlingsCover from '../assets/articles/photo-pepper-seedlings.webp'
import thripCover from '../assets/articles/photo-thrip-on-pepper.webp'

const imageSources = {
  cayennePlant: {
    author: 'Bim24',
    title: 'A little Cayenne Pepper in Cebu, Philippines 2',
    sourceUrl: 'https://commons.wikimedia.org/wiki/File:A_little_Cayenne_Pepper_in_Cebu,_Philippines_2.jpg',
    license: 'CC0',
    licenseUrl: 'https://creativecommons.org/publicdomain/zero/1.0/',
  },
  pepperSeedlings: {
    author: 'Pascal Kings',
    title: 'Sweet pepper seedlings',
    sourceUrl: 'https://commons.wikimedia.org/wiki/File:Sweet_pepper_seedlings.jpg',
    license: 'CC BY 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by/4.0/',
  },
  bacterialLeafSpot: {
    author: 'Scot Nelson',
    title: 'Bacterial leaf spot of pepper (Capsicum sp.) (43614805831)',
    sourceUrl: 'https://commons.wikimedia.org/wiki/File:Bacterial_leaf_spot_of_pepper_(Capsicum_sp.)_(43614805831).jpg',
    license: 'CC0',
    licenseUrl: 'https://creativecommons.org/publicdomain/zero/1.0/',
  },
  capsicumFruit: {
    author: 'Prenn',
    title: 'Capsicum annuum var 01',
    sourceUrl: 'https://commons.wikimedia.org/wiki/File:Capsicum_annuum_var_01.JPG',
    license: 'CC BY-SA 3.0',
    licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
  },
  thrip: {
    author: 'Rhododendrites',
    title: 'Thrip on cayenne pepper leaf',
    sourceUrl: 'https://commons.wikimedia.org/wiki/File:Thrip_on_cayenne_pepper_leaf.jpg',
    license: 'CC BY-SA 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
  },
}

const coverImages = {
  1: {
    src: cayennePlantCover,
    alt: 'Tanaman cabai cayenne tumbuh di tanah terbuka.',
    attribution: imageSources.cayennePlant,
  },
  2: {
    src: pepperSeedlingsCover,
    alt: 'Bibit tanaman cabai muda tumbuh di tray semai.',
    attribution: imageSources.pepperSeedlings,
  },
  3: {
    src: bacterialLeafSpotCover,
    alt: 'Daun tanaman cabai dengan gejala bercak daun bakteri.',
    attribution: imageSources.bacterialLeafSpot,
  },
  4: {
    src: pepperSeedlingsCover,
    alt: 'Bibit tanaman cabai muda tumbuh di tray semai.',
    attribution: imageSources.pepperSeedlings,
  },
  5: {
    src: cayennePlantCover,
    alt: 'Daun dan batang tanaman cabai cayenne.',
    attribution: imageSources.cayennePlant,
  },
  6: {
    src: thripCover,
    alt: 'Seekor thrips terlihat pada permukaan daun cabai.',
    attribution: imageSources.thrip,
  },
  7: {
    src: capsicumFruitCover,
    alt: 'Buah Capsicum annuum matang pada tanaman.',
    attribution: imageSources.capsicumFruit,
  },
}

export const ARTICLES = articleData.map((article) => ({
  ...article,
  coverImage: coverImages[article.id].src,
  coverImageAlt: coverImages[article.id].alt,
  coverImageAttribution: coverImages[article.id].attribution,
}))

export const ARTICLE_CATEGORIES = [
  'Semua',
  ...new Set(ARTICLES.map((article) => article.category)),
]

export function formatArticleDate(date) {
  return new Intl.DateTimeFormat('id-ID', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${date}T00:00:00`))
}
