"""Reading the list of people from CSV (any delimiter, any Excel encoding) or .xlsx,
and writing certificate IDs back into a CSV so it stays the one master list."""
import codecs
import csv
import datetime
import io
import os

from .config import CertqrError, warn

NAME_COLS = ("name", "full name", "full_name", "fullname")
FIRST_COLS = ("first name", "first_name", "firstname", "given name", "given_name")
LAST_COLS = ("last name", "last_name", "lastname", "surname", "family name", "family_name")
DELIMITERS = (",", ";", "\t", "|")


def _norm(h):
    return " ".join(str(h).replace("\ufeff", "").split()).lower()


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat() if v.time() == datetime.time() else v.isoformat(" ")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


class PeopleList:
    def __init__(self, path):
        if not os.path.isfile(path):
            raise CertqrError(f"List of people not found: {path}")
        self.path = path
        self.kind = "xlsx" if path.lower().endswith((".xlsx", ".xlsm")) else "csv"
        self.delimiter, self.bom, self.encoding, self.newline = ",", False, "utf-8", "\n"
        rows = self._read_xlsx() if self.kind == "xlsx" else self._read_csv()
        while rows and not any(c.strip() for c in rows[0]):
            rows.pop(0)
        if not rows:
            raise CertqrError(f"{os.path.basename(path)} is empty.")
        self.header = rows[0]
        self.rows = rows[1:]
        self.keys = [_norm(h) for h in self.header]
        self.col = {}
        for canon, names in (("name", NAME_COLS), ("first", FIRST_COLS), ("last", LAST_COLS),
                             ("workshop", ("workshop",)), ("date", ("date",)), ("id", ("id",))):
            for i, k in enumerate(self.keys):
                if k in names:
                    self.col[canon] = i
                    break
        if "name" not in self.col and not ("first" in self.col and "last" in self.col):
            found = ", ".join(repr(h) for h in self.header if str(h).strip()) or "nothing"
            raise CertqrError(
                f"{os.path.basename(path)} needs a column called 'name' (found {found}).\n"
                "  Rename the column that holds the names to: name\n"
                "  (Separate 'first name' and 'last name' columns also work.)")

    def _read_csv(self):
        with open(self.path, "rb") as f:
            raw = f.read()
        self.bom = raw.startswith(codecs.BOM_UTF8)
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            self.encoding = "cp1252"                 # older Excel "CSV" on Windows
            text = raw.decode("cp1252")
        if "\r\n" in text:
            self.newline = "\r\n"
        first = next((ln for ln in text.splitlines() if ln.strip()), "")
        self.delimiter = max(DELIMITERS, key=first.count) if first else ","
        if first and first.count(self.delimiter) == 0:
            self.delimiter = ","
        return [list(r) for r in csv.reader(io.StringIO(text, newline=""), delimiter=self.delimiter)]

    def _read_xlsx(self):
        try:
            import openpyxl
        except ImportError:
            raise CertqrError("Reading .xlsx needs openpyxl: pip install openpyxl\n"
                              "  (or save the sheet as CSV and use that)")
        wb = openpyxl.load_workbook(self.path, read_only=True, data_only=True)
        rows = [[_cell(c) for c in row] for row in wb.active.iter_rows(values_only=True)]
        wb.close()
        return rows

    def _get(self, row, canon):
        i = self.col.get(canon)
        return row[i].strip() if i is not None and i < len(row) else ""

    def entries(self):
        """(row number, fields) for every row with a name. `fields` has every column
        under its lower-cased header plus name / workshop / date / id."""
        for n, row in enumerate(self.rows):
            if "name" in self.col:
                name = self._get(row, "name")
            else:
                name = f"{self._get(row, 'first')} {self._get(row, 'last')}"
            name = " ".join(name.split())
            if not name:
                continue
            fields = {k: (row[i].strip() if i < len(row) else "") for i, k in enumerate(self.keys) if k}
            fields.update(name=name, workshop=self._get(row, "workshop"),
                          date=self._get(row, "date"), id=self._get(row, "id").upper())
            yield n, fields

    def line(self, n):
        """Line number in the file for data row n (for error messages)."""
        return n + 2

    def write_ids(self, ids):
        """Put each person's ID into the 'id' column (added if missing). Returns True
        if the file changed. Only CSV files are rewritten."""
        if self.kind != "csv":
            return False
        header = list(self.header)
        rows = [list(r) for r in self.rows]
        if "id" in self.col:
            idx = self.col["id"]
        else:
            header.append("id")
            idx = len(header) - 1
        changed = "id" not in self.col
        for n, cid in ids.items():
            row = rows[n]
            if len(row) <= idx:
                row.extend([""] * (idx + 1 - len(row)))
            if row[idx] != cid:
                row[idx] = cid
                changed = True
        if not changed:
            return False
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=self.delimiter, lineterminator=self.newline)
        w.writerow(header)
        w.writerows(rows)
        enc = "utf-8-sig" if self.bom else self.encoding
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding=enc, newline="") as f:
                f.write(buf.getvalue())
            os.replace(tmp, self.path)
        except OSError as e:
            if os.path.exists(tmp):
                os.remove(tmp)
            warn(f"could not save the IDs into {self.path} ({e.strerror}). "
                 "Is it open in Excel? Close it and run again.")
            return False
        return True
