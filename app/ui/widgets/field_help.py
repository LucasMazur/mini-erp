import unicodedata

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QToolButton,
    QWidget,
)


_FIELD_GUIDES = {
    "nome": (
        "Use um nome curto e fácil de reconhecer. Evite nomes genéricos como "
        "'Item 1'; prefira, por exemplo, 'PLA preto 1,75 mm'."
    ),
    "codigo": (
        "O código é gerado automaticamente pelo sistema. Use-o para localizar "
        "o cadastro e não tente alterá-lo."
    ),
    "categoria": (
        "Escolha a categoria que melhor organiza este cadastro. Se a opção ainda "
        "não existir, cadastre a categoria antes e depois volte a este formulário."
    ),
    "unidade": (
        "Selecione a unidade usada para controlar e movimentar este item. "
        "Mantenha a mesma unidade nas compras, receitas e estoque."
    ),
    "estoque minimo": (
        "Informe a quantidade que serve como limite de alerta. Quando o saldo "
        "chegar a esse valor ou ficar abaixo dele, o material aparecerá na área "
        "de atenção do estoque. Use 0 se não quiser definir um mínimo."
    ),
    "estoque ideal": (
        "Informe quanto deseja ter disponível após a reposição. Exemplo: saldo "
        "260 g e estoque ideal 2.000 g significa sugerir a compra de 1.740 g."
    ),
    "preco de venda": (
        "Informe o preço padrão cobrado por uma unidade. O sistema usa esse "
        "valor como sugestão na venda; confira custos e margem antes de definir."
    ),
    "quantidade": (
        "Informe quantas unidades ou quanto material será movimentado. Confira "
        "a unidade exibida ao lado do campo antes de salvar."
    ),
    "data": (
        "Use a data em que a operação realmente aconteceu. Ela afeta os relatórios "
        "e os totais do período."
    ),
    "fornecedor": (
        "Selecione quem forneceu os materiais. Se ainda não estiver cadastrado, "
        "salve o fornecedor primeiro e retorne a esta operação."
    ),
    "produto": (
        "Selecione o produto acabado correto. Confira o código e a descrição para "
        "evitar registrar a operação no produto errado."
    ),
    "material": (
        "Selecione a matéria-prima usada. Confira a descrição e a unidade antes "
        "de informar a quantidade."
    ),
    "receita": (
        "Escolha a receita que define os materiais necessários para fabricar o "
        "produto. A produção só pode usar uma versão finalizada."
    ),
    "versao": (
        "Selecione a versão finalizada da receita. Ela determina os materiais e "
        "as quantidades que serão baixados durante a produção."
    ),
    "desconto": (
        "Informe o desconto total desta venda em reais. Ele não pode ser maior "
        "que o subtotal dos produtos."
    ),
    "forma de pagamento": (
        "Selecione como o cliente pagou. Registre a forma real para manter o "
        "histórico de vendas consistente."
    ),
    "pagamento": (
        "Selecione a forma de pagamento utilizada nesta operação."
    ),
    "observacoes": (
        "Campo opcional. Registre detalhes úteis para lembrar o pedido, como "
        "personalização, canal de venda ou combinação feita com o cliente."
    ),
    "descricao": (
        "Explique características que ajudam a identificar ou vender o item. "
        "Inclua tamanho, cor, modelo ou detalhes importantes, quando aplicável."
    ),
    "valor": (
        "Informe o valor em reais da operação. Confira se está registrando uma "
        "entrada ou saída e se o valor corresponde ao comprovante."
    ),
    "telefone": (
        "Informe um telefone válido para contato com o cliente ou fornecedor."
    ),
    "email": (
        "Informe um endereço de e-mail válido, caso seja necessário contato por e-mail."
    ),
    "aplicar a": (
        "Defina se esta categoria será usada para produtos acabados ou materiais. "
        "Escolha o tipo correto para que a categoria apareça nos cadastros correspondentes."
    ),
    "tipo de comissao": (
        "Escolha como a comissão será calculada (por percentual ou valor fixo). "
        "Depois preencha o campo Comissão usando a mesma regra selecionada."
    ),
    "comissao": (
        "Informe a taxa ou o valor de comissão conforme o tipo escolhido. "
        "Confira se o valor corresponde ao acordo com o vendedor."
    ),
    "responsavel": (
        "Informe a pessoa responsável pelo contato ou pela loja consignada. "
        "Use o nome que permita identificar quem acompanha a operação."
    ),
    "endereco": (
        "Informe o endereço completo, incluindo rua, número, complemento e cidade, "
        "quando esses dados forem necessários para entrega ou contato."
    ),
    "documento": (
        "Informe o CPF ou CNPJ do fornecedor, quando disponível. Confira os dígitos "
        "com o documento oficial antes de salvar."
    ),
    "frete": (
        "Informe o valor total do frete desta compra em reais. Se não houve frete, "
        "mantenha zero. O valor é considerado no custo registrado da compra."
    ),
    "nota fiscal": (
        "Informe o número da nota fiscal ou documento de compra para localizar "
        "a operação posteriormente. Se não houver documento, deixe em branco."
    ),
    "unidade de compra": (
        "Selecione a unidade indicada pelo fornecedor na compra. O sistema usa essa "
        "unidade para converter a quantidade para a unidade de estoque do material."
    ),
    "valor total do item": (
        "Informe o valor total pago por este item da compra, não o valor de cada "
        "unidade. Exemplo: 2 rolos que custaram R$ 80 no total, informe R$ 80."
    ),
    "tipo": (
        "Escolha o tipo que corresponde à operação. Essa escolha pode alterar "
        "como o sistema registra o movimento e apresenta os relatórios."
    ),
}


def _normalize(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(text.casefold().replace("*", "").replace(":", "").split())


def _guide_for(label, form_title):
    normalized = _normalize(label)
    for key, guide in _FIELD_GUIDES.items():
        if key in normalized:
            return guide

    clean_label = label.replace("*", "").strip().rstrip(":")
    return (
        f"Este campo registra {clean_label.lower()} no formulário '{form_title}'.\n\n"
        "Como preencher:\n"
        "1. Confira a informação na origem da operação (pedido, nota ou cadastro).\n"
        "2. Preencha com o dado real, sem estimar quando houver um valor exato.\n"
        "3. Revise este campo e os demais antes de salvar."
    )



def create_help_button(parent, label, guide=None, form_title=None):
    button = QToolButton(parent)
    button.setText("?")
    button.setObjectName("field_help_button")
    button.setToolTip(f"Ajuda sobre: {label.replace('*', '').strip()}")
    button.setAutoRaise(True)
    button.setCursor(Qt.CursorShape.WhatsThisCursor)
    button.setFixedSize(20, 20)
    help_text = guide or _guide_for(label, form_title or "Cadastro")
    button.clicked.connect(
        lambda checked=False, text=help_text, name=label, owner=parent:
            QMessageBox.information(
                owner,
                f"Como preencher — {name.replace('*', '').strip()}",
                text,
            )
    )
    return button


def add_field_help(form, form_title=None):
    """Adds a small contextual help button beside each labeled form field."""
    if not isinstance(form, QFormLayout):
        return

    title = form_title or "Cadastro"
    for row in range(form.rowCount()):
        label_item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
        field_item = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
        if label_item is None or field_item is None:
            continue

        label_widget = label_item.widget()
        if not isinstance(label_widget, QLabel):
            continue
        field_widget = field_item.widget()
        if field_widget is None:
            continue

        label_text = label_widget.text()
        label_widget.setParent(None)

        wrapper = QWidget()
        row_layout = QHBoxLayout(wrapper)
        row_layout.setContentsMargins(0, 0, 4, 0)
        row_layout.setSpacing(5)
        row_layout.addWidget(label_widget)
        row_layout.addStretch()

        help_button = QToolButton()
        help_button.setText("?")
        help_button.setObjectName("field_help_button")
        help_button.setToolTip(f"Ajuda sobre: {label_text.replace('*', '').strip()}")
        help_button.setAutoRaise(True)
        help_button.setCursor(Qt.CursorShape.WhatsThisCursor)
        help_button.setFixedSize(20, 20)
        guide = _guide_for(label_text, title)
        help_button.clicked.connect(
            lambda checked=False, text=guide, name=label_text, parent=wrapper: QMessageBox.information(
                parent,
                f"Como preencher — {name.replace('*', '').strip()}",
                text,
            )
        )
        row_layout.addWidget(help_button)
        form.setWidget(row, QFormLayout.ItemRole.LabelRole, wrapper)
