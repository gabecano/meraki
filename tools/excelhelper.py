from openpyxl import Workbook

# xlsxwriter is a faster, write-only alternative

wb = Workbook()

# Sheet exists by default
wb["Sheet"].title = "vSphere Info"


def write_row(LIST, SHEET, FILENAME, ROW):
    """
    INPUT:
        LIST:     list
        SHEET:    string
        FILENAME: string
    Take list and write it to cells
    """
    # 1 based index
    col = 1
    if SHEET not in wb.sheetnames:
        wb.create_sheet(SHEET)
    active_ws = wb[SHEET]
    for i in range(len(LIST)):
        # i = 0 on first run
        active_ws.cell(ROW, col + i).value = LIST[i]

    wb.save(FILENAME + ".xlsx")
