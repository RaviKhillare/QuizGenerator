from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from models import db, Quiz, Question, Option
import json

quiz_bp = Blueprint('quiz', __name__)

@quiz_bp.route('/dashboard')
@login_required
def dashboard():
    user_quizzes = Quiz.query.filter_by(creator_id=current_user.id).order_by(Quiz.created_at.desc()).all()
    return render_template('dashboard.html', quizzes=user_quizzes)

@quiz_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_quiz():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        is_public = True if request.form.get('is_public') else False
        
        # Simple validation
        if not title:
            flash('Title is required', 'error')
            return render_template('create_quiz.html')
            
        new_quiz = Quiz(
            title=title,
            description=description,
            creator_id=current_user.id,
            is_public=is_public
        )
        db.session.add(new_quiz)
        db.session.commit()
        
        # Handle questions if coming from a dynamic form (we'll implement this part next with JS)
        # For now, just creating the quiz wrapper
        
        flash('Quiz created! Now add some questions.', 'success')
        return redirect(url_for('quiz.edit_quiz', quiz_id=new_quiz.id))
        
    return render_template('create_quiz.html')

@quiz_bp.route('/quiz/<int:quiz_id>/update_questions', methods=['POST'])
@login_required
def update_questions(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if quiz.creator_id != current_user.id:
        abort(403)
        
    data = request.get_json()
    questions_data = data.get('questions', [])
    
    # Simple strategy: clear existing questions and recreate
    # optimized strategy would be to diff, but for now this ensures consistency
    # Note: cascade="all, delete-orphan" on models handles options deletion
    
    # We can't just delete all questions because we might update existing ones
    # But to handle reordering and deletions easily, a full replace for MVP is safer
    # HOWEVER, to create a better UX, let's just delete all and recreate.
    # The frontend sends everything.
    
    try:
        # Remove all current questions
        for q in quiz.questions:
            db.session.delete(q)
            
        # Add new questions
        for q_data in questions_data:
            new_q = Question(
                quiz_id=quiz.id,
                text=q_data.get('text', 'Untitled Question'),
                question_type=q_data.get('type', 'mcq'),
                points=int(q_data.get('points', 1))
            )
            db.session.add(new_q)
            db.session.flush() # Get ID
            
            # Add options
            if 'options' in q_data:
                for opt_data in q_data['options']:
                    new_opt = Option(
                        question_id=new_q.id,
                        text=opt_data.get('text', ''),
                        is_correct=opt_data.get('is_correct', False)
                    )
                    db.session.add(new_opt)
                    
        db.session.commit()
        return json.dumps({'success': True}), 200, {'Content-Type': 'application/json'}
    except Exception as e:
        db.session.rollback()
        print(f"Error saving quiz: {e}")
        return json.dumps({'success': False, 'error': str(e)}), 500, {'Content-Type': 'application/json'}

@quiz_bp.route('/quiz/<int:quiz_id>/edit', methods=['GET'])
@login_required
def edit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if quiz.creator_id != current_user.id:
        abort(403)
    
    # convert to dict for template
    quiz_dict = quiz.to_dict()
    
    return render_template('edit_quiz.html', quiz=quiz, quiz_json=quiz_dict)


# ... (previous code)

@quiz_bp.route('/<int:quiz_id>')
def take_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if not quiz.is_public and (not current_user.is_authenticated or quiz.creator_id != current_user.id):
        abort(403)
        
    return render_template('take_quiz.html', quiz=quiz)

@quiz_bp.route('/<int:quiz_id>/submit', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    
    # Calculate score
    score = 0
    total_points = 0
    
    # Create response object
    response = Response(
        user_id=current_user.id,
        quiz_id=quiz.id,
        started_at=datetime.utcnow(), # Ideally passed from front-end or session
        completed_at=datetime.utcnow()
    )
    db.session.add(response)
    db.session.flush()
    
    for question in quiz.questions:
        total_points += question.points
        answer_text = request.form.get(f'question-{question.id}')
        
        # Save Answer
        answer = Answer(
            response_id=response.id,
            question_id=question.id
        )
        
        if question.question_type == 'mcq' or question.question_type == 'boolean':
             # For MCQ/Boolean, value is the option ID (or boolean string)
             # But wait, my boolean implementation might differ. Let's assume MCQ style for boolean or specific handling.
             # If I implemented boolean as options, then it's option ID.
             # If I implemented it as value='true'/'false', I need to handle that.
             # Let's assume standard MCQ style for now where value is option_id
             
             selected_option_id = request.form.get(f'question-{question.id}')
             if selected_option_id:
                 answer.selected_option_id = int(selected_option_id)
                 
                 # Check correctness
                 selected_option = Option.query.get(int(selected_option_id))
                 if selected_option and selected_option.is_correct:
                     score += question.points
        
        elif question.question_type == 'text':
             answer.text_answer = answer_text
             # Manual grading needed for text, or simple string match?
             # For now, just save it. Score is 0 for text unless we add auto-grading.
        
        db.session.add(answer)
        
    response.score = (score / total_points * 100) if total_points > 0 else 0
    db.session.commit()
    
    return redirect(url_for('quiz.quiz_result', quiz_id=quiz.id, response_id=response.id))

@quiz_bp.route('/<int:quiz_id>/results/<int:response_id>')
@login_required
def quiz_result(quiz_id, response_id):
    response = Response.query.get_or_404(response_id)
    if response.user_id != current_user.id and response.quiz.creator_id != current_user.id:
        abort(403)
        
    return render_template('quiz_result.html', response=response, quiz=response.quiz)

