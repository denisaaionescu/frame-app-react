export const cardColors = [
  "#E4ECC9", // verde deschis
  "#FFF3E8", // bej
  "#F5E1F5", // mov deschis
  "#F5E1E1", // roz
  "#D4E5F7", // albastru deschis
  "#FCE4D6", // portocaliu deschis
  "#E5F0E8", // verde mentă pastel
  "#FDF6E3", // vanilie
  "#E8E4F0", // lavandă pastel
  "#F9E8E8", // coral pastel
  "#E3EDF5", // baby blue
  "#F5ECD9", // piersică pastel
];


export const cardColorsDark = [
  "#C8D4A9", // verde închis
  "#eeded0ff", // bej închis
  "#D9C5D9", // mov închis
  "#EDCDCD", // roz închis
  "#B8C9DB", // albastru închis
  "#E0C8BA", // portocaliu închis
  "#C9D4CC", // verde mentă închis
  "#E1D9C7", // vanilie închis
  "#CCC8D4", // lavandă închis
  "#DDCCCC", // coral închis
  "#C7D1D9", // baby blue închis
  "#D9D0BD", // piersică închis
];

export const defaultColor = "#F6EDE3";
export const defaultColorDark = "#D4C8BC";


export function getGalleryColor(galleryName: string, galleries: string[]): string {
  const index = galleries.indexOf(galleryName);
  if (index === -1) return defaultColor;
  return cardColors[index % cardColors.length];
}


export function getGalleryColorDark(galleryName: string, galleries: string[]): string {
  const index = galleries.indexOf(galleryName);
  if (index === -1) return defaultColorDark;
  return cardColorsDark[index % cardColorsDark.length];
}
