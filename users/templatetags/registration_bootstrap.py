from django import template

register = template.Library()


@register.simple_tag
def registration_input(field):
    classes = field.field.widget.attrs.get("class", "").split()
    classes.append("form-control")
    if field.errors:
        classes.append("is-invalid")

    return field.as_widget(attrs={"class": " ".join(dict.fromkeys(classes))})