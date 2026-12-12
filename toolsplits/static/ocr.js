/*
 * Toolsplits OCR: read text from images and PDFs, entirely in the browser.
 *
 * - Images (PNG, JPG, WebP, GIF, BMP) are read with Tesseract.js.
 * - PDFs are opened with PDF.js. Pages that already contain real text are
 *   read directly (instant and exact). Scanned pages with no text layer are
 *   rendered to an image and read with Tesseract.js.
 *
 * Both libraries are loaded from a CDN only the first time a file is used,
 * so the page stays fast for people who only paste text. Files never leave
 * the user's device.
 */
const ToolsplitsOCR = (() => {
  const TESSERACT_URL = "https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js";
  const PDFJS_URL = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs";
  const PDFJS_WORKER_URL = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs";

  const IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp", "image/gif", "image/bmp"];
  const MAX_PDF_PAGES = 30;
  // A PDF page with fewer characters than this is treated as a scan and OCR'd.
  const MIN_TEXT_LAYER_CHARS = 20;
  // Render scanned PDF pages at 2x so small print is still readable.
  const PDF_RENDER_SCALE = 2;

  let tesseractLoading = null;
  let workerPromise = null;
  let pdfjsPromise = null;
  let reportProgress = () => {};

  function isPdf(file) {
    return file.type === "application/pdf" || /\.pdf$/i.test(file.name || "");
  }

  function isSupported(file) {
    return isPdf(file) || IMAGE_TYPES.includes(file.type);
  }

  function loadScript(url) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = url;
      script.onload = resolve;
      script.onerror = () => reject(new Error("Couldn't load the text reader. Check your internet connection."));
      document.head.appendChild(script);
    });
  }

  async function getWorker() {
    if (!tesseractLoading) {
      tesseractLoading = loadScript(TESSERACT_URL).catch((error) => {
        tesseractLoading = null;
        throw error;
      });
    }
    await tesseractLoading;
    if (!workerPromise) {
      workerPromise = Tesseract.createWorker("eng", 1, {
        logger: (message) => {
          if (message.status === "recognizing text") {
            reportProgress(Math.round(message.progress * 100));
          }
        },
      }).catch((error) => {
        workerPromise = null;
        throw error;
      });
    }
    return workerPromise;
  }

  async function getPdfjs() {
    if (!pdfjsPromise) {
      pdfjsPromise = import(PDFJS_URL)
        .then((pdfjs) => {
          pdfjs.GlobalWorkerOptions.workerSrc = PDFJS_WORKER_URL;
          return pdfjs;
        })
        .catch(() => {
          pdfjsPromise = null;
          throw new Error("Couldn't load the PDF reader. Check your internet connection.");
        });
    }
    return pdfjsPromise;
  }

  async function recognize(image, onProgress, label) {
    onProgress(`${label}: loading text reader…`);
    const worker = await getWorker();
    reportProgress = (percent) => onProgress(`${label}: reading text… ${percent}%`);
    try {
      const { data } = await worker.recognize(image);
      return data.text;
    } finally {
      reportProgress = () => {};
    }
  }

  function textFromTextLayer(content) {
    let text = "";
    for (const item of content.items) {
      if (!("str" in item)) continue;
      text += item.str;
      text += item.hasEOL ? "\n" : " ";
    }
    return text.replace(/[ \t]+\n/g, "\n").replace(/[ \t]{2,}/g, " ").trim();
  }

  async function readPdf(file, onProgress) {
    onProgress("Opening PDF…");
    const pdfjs = await getPdfjs();
    // loadingTask.destroy() works in every PDF.js version (pdf.destroy() does not).
    const loadingTask = pdfjs.getDocument({ data: await file.arrayBuffer() });
    const pages = [];
    let totalPages = 0;
    try {
      const pdf = await loadingTask.promise;
      totalPages = pdf.numPages;
      const pageCount = Math.min(totalPages, MAX_PDF_PAGES);

      for (let number = 1; number <= pageCount; number += 1) {
        const label = `Page ${number} of ${pageCount}`;
        onProgress(`${label}…`);
        const page = await pdf.getPage(number);
        let text = textFromTextLayer(await page.getTextContent());

        if (text.replace(/\s/g, "").length < MIN_TEXT_LAYER_CHARS) {
          // No usable text layer: this page is probably a scan, so OCR it.
          const viewport = page.getViewport({ scale: PDF_RENDER_SCALE });
          const canvas = document.createElement("canvas");
          canvas.width = Math.ceil(viewport.width);
          canvas.height = Math.ceil(viewport.height);
          await page.render({ canvasContext: canvas.getContext("2d"), viewport }).promise;
          text = await recognize(canvas, onProgress, label);
          canvas.width = canvas.height = 0; // free memory
        }
        pages.push(text.trim());
        page.cleanup();
      }
    } finally {
      await loadingTask.destroy();
    }

    const note = totalPages > MAX_PDF_PAGES
      ? `\n\n[Only the first ${MAX_PDF_PAGES} of ${totalPages} pages were read.]`
      : "";
    return pages.filter(Boolean).join("\n\n") + note;
  }

  /** Read all text from an image or PDF file. onProgress receives status messages. */
  async function extractText(file, onProgress = () => {}) {
    if (isPdf(file)) return readPdf(file, onProgress);
    if (!IMAGE_TYPES.includes(file.type)) {
      throw new Error("That file type isn't supported. Try a PNG, JPG, WebP, or PDF.");
    }
    return recognize(file, onProgress, "Image");
  }

  return { extractText, isSupported };
})();
