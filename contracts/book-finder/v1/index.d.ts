export interface BookReference {
  id: string;
  title: string;
}

export interface BookFinderOptions {
  onSelect: (book: BookReference) => void;
  onClose: () => void;
}

export interface BookFinderModule {
  mount(container: HTMLElement, options: BookFinderOptions): () => void;
}
