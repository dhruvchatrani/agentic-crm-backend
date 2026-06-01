from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import EmailTemplate, User
from schemas import EmailTemplateCreate, EmailTemplateUpdate, EmailTemplateResponse
from dependencies import get_current_user
from utils.logger import logger

router = APIRouter(prefix="/api/templates", tags=["Email Templates"])

@router.post("", response_model=EmailTemplateResponse, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: EmailTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    existing = db.query(EmailTemplate).filter(
        EmailTemplate.client_id == current_user.client_id,
        EmailTemplate.name == payload.name
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A template with this name already exists."
        )

    template = EmailTemplate(
        client_id=current_user.client_id,
        name=payload.name,
        subject=payload.subject,
        body=payload.body
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    logger.info(f"Email template created: {template.name}", extra={"client_id": current_user.client_id})
    return _format_template(template, current_user.client_id)


@router.get("", response_model=list[EmailTemplateResponse])
def list_templates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    templates = db.query(EmailTemplate).filter(
        EmailTemplate.client_id == current_user.client_id
    ).order_by(EmailTemplate.created_at.desc()).all()
    return [_format_template(t, current_user.client_id) for t in templates]


@router.get("/{template_id}", response_model=EmailTemplateResponse)
def get_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    template = db.query(EmailTemplate).filter(
        EmailTemplate.id == template_id,
        EmailTemplate.client_id == current_user.client_id
    ).first()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
    return _format_template(template, current_user.client_id)


@router.put("/{template_id}", response_model=EmailTemplateResponse)
def update_template(
    template_id: int,
    payload: EmailTemplateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    template = db.query(EmailTemplate).filter(
        EmailTemplate.id == template_id,
        EmailTemplate.client_id == current_user.client_id
    ).first()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")

    if payload.name is not None:
        template.name = payload.name
    if payload.subject is not None:
        template.subject = payload.subject
    if payload.body is not None:
        template.body = payload.body

    db.commit()
    db.refresh(template)
    logger.info(f"Email template updated: {template.name}", extra={"client_id": current_user.client_id})
    return _format_template(template, current_user.client_id)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    template = db.query(EmailTemplate).filter(
        EmailTemplate.id == template_id,
        EmailTemplate.client_id == current_user.client_id
    ).first()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found.")
    db.delete(template)
    db.commit()
    logger.info(f"Email template deleted: {template.name}", extra={"client_id": current_user.client_id})


def _format_template(template: EmailTemplate, client_id: int) -> dict:
    return {
        "id": template.id,
        "client_id": client_id,
        "name": template.name,
        "subject": template.subject,
        "body": template.body,
        "created_at": template.created_at.isoformat() if template.created_at else "",
        "updated_at": template.updated_at.isoformat() if template.updated_at else "",
    }
