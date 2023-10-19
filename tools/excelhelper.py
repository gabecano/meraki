from openpyxl import Workbook

# xlsxwriter is a faster, write-only alternative

wb = Workbook()

# Sheet exists by default
wb["Sheet"].title = "Default"


def write_row(LIST, SHEET, FILENAME, ROW_INDX):
    """
    INPUT:
        LIST:     list
        SHEET:    string
        FILENAME: string
        ROW_INDX: int
    Take list and write it to cells
    """
    # 1 based index
    col = 1
    if SHEET not in wb.sheetnames:
        wb.create_sheet(SHEET)
    active_ws = wb[SHEET]
    for i in range(len(LIST)):
        # i = 0 on first run
        active_ws.cell(ROW_INDX, col + i).value = LIST[i]

    wb.save(FILENAME + ".xlsx")
