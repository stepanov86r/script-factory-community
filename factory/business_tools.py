import csv
import io
import json
from decimal import Decimal,InvalidOperation,localcontext
from .common import MAX_TEXT,secret

MAX_ROWS=200000

def read_csv(p,delimiter=',',encoding='utf-8-sig'):
    if len(delimiter)!=1 or delimiter in {'\r','\n','\0'}:raise ValueError('Разделитель должен быть одним допустимым символом')
    if encoding not in {'utf-8-sig','utf-8','cp1251'}:raise ValueError('Кодировка: utf-8-sig, utf-8 или cp1251')
    if p.suffix.lower() not in {'.csv','.tsv'}:raise ValueError('Ожидается CSV/TSV')
    if secret(p):raise ValueError('Файл секретов исключён')
    if p.stat().st_size>MAX_TEXT:raise ValueError('CSV больше 2 MiB: выберите меньший файл')
    try:text=p.read_text(encoding=encoding,errors='strict')
    except UnicodeError:raise ValueError('Не удалось декодировать CSV. Явно выберите UTF-8 или Windows-1251.') from None
    try:rows=list(csv.reader(io.StringIO(text,newline=''),delimiter=delimiter,strict=True))
    except csv.Error:raise ValueError('Некорректная структура CSV или слишком длинное поле') from None
    if not rows:raise ValueError('Пустой CSV')
    headers=rows[0]
    if not headers or any(not h for h in headers) or len(set(headers))!=len(headers):raise ValueError('Пустые или повторяющиеся заголовки')
    if len(rows)>MAX_ROWS:raise ValueError('Слишком много строк')
    return headers,rows[1:]

def encode_csv(headers,rows,delimiter):
    stream=io.StringIO(newline='');w=csv.writer(stream,delimiter=delimiter);w.writerow(headers);w.writerows(rows)
    return ('\ufeff'+stream.getvalue()).encode('utf-8')

def column_info(headers):
    return {'columns':headers[:20],'column_count':len(headers),'columns_truncated':len(headers)>20}

def formula_count(rows):
    return sum(1 for row in rows for cell in row if cell.lstrip().startswith(('=','+','-','@')))

def run(ident,p,a):
    delimiter=a.get('delimiter','\t' if p.suffix.lower()=='.tsv' else ',')
    encoding=a.get('encoding','utf-8-sig')
    headers,rows=read_csv(p,delimiter,encoding);rows_in=len(rows)
    bad=[i+2 for i,row in enumerate(rows) if len(row)!=len(headers)]
    if ident=='BZ01':
        return {'rows':len(rows),**column_info(headers),'encoding':encoding,
                'invalid_rows':bad[:100],'invalid_row_count':len(bad),'invalid_rows_truncated':len(bad)>100,
                'valid':not bad,'formula_like_cells':formula_count(rows)},None
    if bad:raise ValueError('Число полей не совпадает с заголовками')
    if ident in {'BZ04','BZ05'}:
        if a.get('column') not in headers:raise ValueError('Колонка не найдена')
        ix=headers.index(a['column'])
    if ident=='BZ05':
        separator=a.get('decimal_separator','.')
        if separator not in {'.',','}:raise ValueError('Десятичный разделитель: точка или запятая')
        nums=[];invalid=[]
        for i,row in enumerate(rows,2):
            try:
                value=row[ix]
                if separator==',':
                    if '.' in value:raise InvalidOperation
                    value=value.replace(',','.')
                elif ',' in value:raise InvalidOperation
                n=Decimal(value)
                if not n.is_finite() or abs(n.adjusted())>10000 or abs(n.as_tuple().exponent)>10000:raise InvalidOperation
                nums.append(n)
            except InvalidOperation:invalid.append(i)
        with localcontext() as ctx:
            ctx.prec=max(28,(max(n.adjusted() for n in nums)-min(n.as_tuple().exponent for n in nums)+len(str(len(nums)))+2) if nums else 28)
            total=sum(nums,Decimal(0))
        return {'rows':len(rows),'numeric':len(nums),'encoding':encoding,'decimal_separator':separator,
                'invalid_lines':invalid[:100],'invalid_row_count':len(invalid),'invalid_rows_truncated':len(invalid)>100,
                'sum':str(total),'min':str(min(nums)) if nums else None,'max':str(max(nums)) if nums else None,'complete':not invalid},None
    if ident=='BZ02':
        inputs=a.get('inputs') or []
        if not inputs:raise ValueError('Нужен --inputs')
        from .common import path_input
        seen={p.resolve()}
        for value in inputs:
            other=path_input(value);resolved=other.resolve()
            if resolved in seen:raise ValueError('Один и тот же файл передан повторно')
            seen.add(resolved)
            h,r=read_csv(other,delimiter,encoding)
            if h!=headers or any(len(row)!=len(headers) for row in r):raise ValueError('Несовместимые заголовки или строки CSV')
            rows.extend(r);rows_in+=len(r)
            if len(rows)>MAX_ROWS:raise ValueError('Слишком много строк после объединения')
    elif ident=='BZ03':rows=list(dict.fromkeys(tuple(row) for row in rows))
    elif ident=='BZ04':
        if 'value' not in a:raise ValueError('Нужен --value')
        rows=[row for row in rows if row[ix]==a['value']]
    elif ident!='BZ06':raise ValueError('Неизвестный CSV-инструмент')
    data={'rows_in':rows_in,'rows_out':len(rows),**column_info(headers),'encoding':encoding,
          'formula_like_cells':formula_count(rows),'formula_policy':'Совпадения в выходных данных; значения сохраняются, формулы не исполняются.'}
    if ident=='BZ03':data['duplicate_rows_removed']=rows_in-len(rows)
    payload=(json.dumps([dict(zip(headers,row)) for row in rows],ensure_ascii=False,indent=2)+'\n').encode('utf-8') if ident=='BZ06' else encode_csv(headers,rows,delimiter)
    return data,payload
