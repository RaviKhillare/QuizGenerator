import unittest
from app import create_app, db
from models import User, Quiz, Question, Option, Response

class QuizTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:' # Use in-memory SQLite for speed/safety
        self.app.config['WTF_CSRF_ENABLED'] = False # Disable CSRF for testing
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def register(self, username, email, password):
        return self.client.post('/auth/register', data=dict(
            username=username,
            email=email,
            password=password
        ), follow_redirects=True)

    def login(self, email, password):
        return self.client.post('/auth/login', data=dict(
            email=email,
            password=password
        ), follow_redirects=True)

    def test_full_flow(self):
        # 1. Register
        rv = self.register('testuser', 'test@example.com', 'password123')
        self.assertIn(b'Account created successfully', rv.data)
        
        # 2. Login
        rv = self.login('test@example.com', 'password123')
        self.assertIn(b'Logged in successfully', rv.data)
        
        # 3. Create Quiz
        rv = self.client.post('/quiz/create', data=dict(
            title='Test Quiz',
            description='A test quiz',
            is_public='on'
        ), follow_redirects=True)
        self.assertIn(b'Test Quiz', rv.data)
        
        # Get Quiz ID (should be 1)
        with self.app.app_context():
            quiz = Quiz.query.first()
            self.assertIsNotNone(quiz)
            quiz_id = quiz.id
            
        # 4. Add Questions (Mocking the JSON call)
        # Note: In real app, we need to handle the CSRF or login session correctly in test client
        # Flask test client handles cookies, so login should persist
        questions_payload = {
            'questions': [
                {
                    'text': 'What is 2+2?',
                    'type': 'mcq',
                    'points': 5,
                    'options': [
                        {'text': '3', 'is_correct': False},
                        {'text': '4', 'is_correct': True}
                    ]
                }
            ]
        }
        rv = self.client.post(f'/quiz/quiz/{quiz_id}/update_questions', json=questions_payload)
        self.assertEqual(rv.status_code, 200)
        
        # Verify questions added
        with self.app.app_context():
            quiz = Quiz.query.get(quiz_id)
            self.assertEqual(len(quiz.questions), 1)
            self.assertEqual(len(quiz.questions[0].options), 2)
            
        # 5. Take Quiz
        # Fetch the form to see question IDs
        rv = self.client.get(f'/quiz/{quiz_id}')
        self.assertIn(b'What is 2+2?', rv.data)
        
        # Submit Quiz
        # Need to know question ID and option ID
        with self.app.app_context():
            q = Question.query.filter_by(quiz_id=quiz_id).first()
            opt_correct = Option.query.filter_by(question_id=q.id, is_correct=True).first()
            
            form_data = {
                f'question-{q.id}': str(opt_correct.id)
            }
            
            rv = self.client.post(f'/quiz/{quiz_id}/submit', data=form_data, follow_redirects=True)
            self.assertIn(b'100%', rv.data)
            self.assertIn(b'Test Quiz', rv.data)

if __name__ == '__main__':
    unittest.main()
