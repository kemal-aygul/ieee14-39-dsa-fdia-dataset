-- Uzun satır içi kodu satır sonunda bölünebilir yapar (xurl \path); yalnız ASCII.
function Code(el)
  if FORMAT:match('latex') and #el.text > 20 and not el.text:find('[{}%%#\\]')
     and not el.text:find('[\128-\255]') then
    return pandoc.RawInline('latex', '\\path{' .. el.text .. '}')
  end
end
-- Kod bloklarını küçük yazıyla basar (klasör ağacı sayfa kenarını aşmasın).
function CodeBlock(el)
  if FORMAT:match('latex') then
    return { pandoc.RawBlock('latex', '{\\footnotesize'), el, pandoc.RawBlock('latex', '}') }
  end
end
