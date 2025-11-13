import os

import aspose.slides as slides

def convert_pptx_to_pdf(pptx_path, pdf_path):
    presentation = slides.Presentation(pptx_path)

    presentation.save(pdf_path, slides.export.SaveFormat.PDF)
    print(f"Successfully converted '{pptx_path}' to '{pdf_path}'")



def find_and_convert_pptx_files(input_folder, output_folder):
    for root, _, files in os.walk(input_folder):
        for file in files:
            if file.endswith('.pptx'):
                pptx_path = os.path.join(root, file)
                pdf_filename = os.path.splitext(file)[0] + '.pdf'
                pdf_path = os.path.join(output_folder, pdf_filename)
                convert_pptx_to_pdf(pptx_path, pdf_path)
                print(f"Converted: {pptx_path} to {pdf_path}")

if __name__ == "__main__":
    input_folder = input("Enter the input folder path: ")
    output_folder = input("Enter the output folder path: ")
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    find_and_convert_pptx_files(input_folder, output_folder)