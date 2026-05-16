
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import random
import json
import os

# تهيئة التطبيق 
# Flask وتحديد المفتاح السري للجلسات
app = Flask(__name__)
app.config['SECRET_KEY'] = 'tournament_secret_key_2026'

# مسار قاعدة البيانات داخل مجلد instance
db_path = os.path.join(app.instance_path, "tournament.db")
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///" + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ربط SQLAlchemy بالتطبيق
db = SQLAlchemy(app)


#  نماذج قاعدة البيانات 

class Participant(db.Model):
    """
    نموذج المشارك: يمثل مشاركاً فردياً أو فريقاً.
    """
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  # اسم الفرد أو اسم الفريق
    student_id = db.Column(db.String(20), unique=True, nullable=False)  # الرقم الجامعي (فردي) أو رقم قائد الفريق
    participant_type = db.Column(db.String(20), nullable=False)  # 'individual' أو 'team'
    team_name = db.Column(db.String(100), nullable=True)  # اسم الفريق (إذا كان فريقاً)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # علاقة واحد-لمتعدد مع أعضاء الفريق ومع النقاط
    members = db.relationship('TeamMember', backref='team', lazy=True, cascade="all, delete-orphan")
    scores = db.relationship('Score', backref='participant', lazy=True, cascade="all, delete-orphan")


class TeamMember(db.Model):
    """
    نموذج عضو الفريق: كل فريق يتكون من 5 أعضاء.
    """
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('participant.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    student_id = db.Column(db.String(20), nullable=False)
    member_order = db.Column(db.Integer, nullable=False)  # ترتيب العضو (1-5)


class Event(db.Model):
    """
    نموذج الحدث: يمثل حدثاً من أحداث البطولة (اسم، وصف، فئة، أقصى نقاط، أيقونة).
    """
    id = db.Column(db.Integer, primary_key=True)
    name_ar = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100), nullable=False)
    description_ar = db.Column(db.Text, nullable=False)
    description_en = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(20), nullable=False)  # 'individual', 'team', 'both'
    max_score = db.Column(db.Integer, default=0)
    icon = db.Column(db.String(50), default='fas fa-question')


class Score(db.Model):
    """
    نموذج النقاط: يربط المشارك بالحدث ويخزن النقاط المكتسبة وحالة الإكمال.
    """
    id = db.Column(db.Integer, primary_key=True)
    participant_id = db.Column(db.Integer, db.ForeignKey('participant.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    score = db.Column(db.Integer, default=0)
    completed = db.Column(db.Boolean, default=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    event = db.relationship('Event', backref='scores')


#  دوال مساعدة 

def get_current_language():
    """الحصول على اللغة الحالية"""
    return session.get('language', 'ar')


def get_current_theme():
    """الحصول على السمة الحالية"""
    return session.get('theme', 'light')


def count_individuals():
    """عدد الأفراد المسجلين"""
    return Participant.query.filter_by(participant_type='individual').count()


def count_teams():
    """عدد الفرق المسجلة"""
    return Participant.query.filter_by(participant_type='team').count()


def can_register_individual():
    """التحقق من إمكانية تسجيل فرد جديد"""
    return count_individuals() < 20


def can_register_team():
    """التحقق من إمكانية تسجيل فريق جديد"""
    return count_teams() < 4


def get_participant_score(participant_id):
    """
    حساب مجموع نقاط المشارك
    مع التحقق من إكمال 5 أحداث على الأقل
    """
    scores = Score.query.filter_by(participant_id=participant_id, completed=True).all()
    total = sum(s.score for s in scores)
    events_completed = len(scores)
    return {
        'total': total,
        'events_completed': events_completed,
        'eligible': events_completed >= 5
    }


def get_event_data(event_id, participant_id):
    """
    الحصول على بيانات الحدث للمشارك
    يتضمن توليد بيانات التحدي ديناميكياً
    """
    event = Event.query.get(event_id)
    if not event:
        return None

    existing_score = Score.query.filter_by(
        participant_id=participant_id,
        event_id=event_id
    ).first()

    # توليد بيانات التحدي بناءً على نوع الحدث
    challenge_data = generate_challenge(event_id)

    return {
        'event': event,
        'existing_score': existing_score,
        'challenge_data': challenge_data
    }


def generate_challenge(event_id):
    """
    توليد بيانات التحدي لكل حدث بناءً على معرف الحدث.
    يُستخدم عند فتح صفحة تفاصيل الحدث.
    """
    # ألوان عربية للتحدي اللون الخادع (لون الخلفية أو النص)
    COLOR_NAMES_AR = ['أحمر', 'أخضر', 'أزرق', 'أصفر', 'برتقالي', 'بنفسجي', 'وردي', 'بني']
    COLOR_NAMES_EN = ['red', 'green', 'blue', 'yellow', 'orange', 'purple', 'pink', 'brown']
    # ألوان CSS فعلية
    COLOR_CSS = {'أحمر': '#e74c3c', 'أخضر': '#27ae60', 'أزرق': '#3498db', 'أصفر': '#f1c40f',
                 'برتقالي': '#e67e22', 'بنفسجي': '#9b59b6', 'وردي': '#e91e63', 'بني': '#795548'}

    def make_color_questions(count):
        """توليد أسئلة تحدي اللون الخادع: اختر المربع الذي مكتوب فيه اللون المطلوب."""
        questions = []
        used = set()
        for _ in range(count):
            # نختار لونين مختلفين للسؤال
            available = [c for c in COLOR_NAMES_AR if c not in used]
            if len(available) < 2:
                available = COLOR_NAMES_AR.copy()
            color_a, color_b = random.sample(available, 2)
            # المربع الأول: لون الخلفية color_a، مكتوب عليه color_b
            # المربع الثاني: لون الخلفية color_b، مكتوب عليه color_a
            # السؤال: اختر المربع الذي مكتوب فيه اللون X (نختار color_a أو color_b عشوائياً)
            asked = random.choice([color_a, color_b])
            # المربع الأيمن مكتوب عليه color_a، الأيسر مكتوب عليه color_b
            correct_side = 'right' if asked == color_a else 'left'
            questions.append({
                'asked_color_ar': asked,
                'asked_color_en': COLOR_NAMES_EN[COLOR_NAMES_AR.index(asked)],
                'left_bg': COLOR_CSS.get(color_a, '#ccc'),
                'left_text': color_b,
                'right_bg': COLOR_CSS.get(color_b, '#ccc'),
                'right_text': color_a,
                'correct': correct_side
            })
        return questions

    challenges = {
        # 1: ترتيب مراحل دورة حياة تطوير البرمجيات (SDLC) - خلط قوي للترتيب
        1: {
            'stages': [
                {'id': 1, 'name_ar': 'التحليل', 'name_en': 'Analysis', 'correct_order': 1},
                {'id': 2, 'name_ar': 'التصميم', 'name_en': 'Design', 'correct_order': 2},
                {'id': 3, 'name_ar': 'التطوير', 'name_en': 'Development', 'correct_order': 3},
                {'id': 4, 'name_ar': 'الاختبار', 'name_en': 'Testing', 'correct_order': 4},
                {'id': 5, 'name_ar': 'النشر', 'name_en': 'Deployment', 'correct_order': 5}
            ],
            # خلط عشوائي للمراحل المعروضة للمشارك
            'shuffled_stages': random.sample([
                {'id': 1, 'name_ar': 'التحليل', 'name_en': 'Analysis'},
                {'id': 2, 'name_ar': 'التصميم', 'name_en': 'Design'},
                {'id': 3, 'name_ar': 'التطوير', 'name_en': 'Development'},
                {'id': 4, 'name_ar': 'الاختبار', 'name_en': 'Testing'},
                {'id': 5, 'name_ar': 'النشر', 'name_en': 'Deployment'}
            ], 5)
        },
        # 2: فك التشفير العكسي
        2: {
            'words': [
                {'encrypted': 'nohtyP', 'correct': 'Python'},
                {'encrypted': 'avaj', 'correct': 'Java'},
                {'encrypted': 'tropElev', 'correct': 'Velvet'},
                {'encrypted': 'noisrevinU', 'correct': 'University'},
                {'encrypted': 'gnimmargorP', 'correct': 'Programming'}
            ]
        },
        # 3: تحدي اللون الخادع (بديل رادار المسافات) - 10 أسئلة أفراد، 15 فرق
        3: {
            'questions_ind': make_color_questions(10),
            'questions_team': make_color_questions(15),
            'time_per_question': 5
        },
        # 4: الحكم الرقمي - رياضي
        4: {
            'scenarios': [
                {
                    'situation_ar': 'لاعب يتلقى كرة من زميله وكان أقرب لخط المرمى من آخر ثاني مدافع لحظة تمرير الكرة له من قبل زميلة في منتصف الملعب واللاعب المستلم يقف في منطقة جزاء الخصم .',
                    'situation_en': 'Player receiving ball closer to goal line than second to last defender',
                    'position': 'offside',
                },
                {
                    'situation_ar': 'الكرة تجاوزت بكامل محيطها خط المرمى من تحت العارضة',
                    'situation_en': 'Ball completely crossed the goal line under the bar',
                    'position': 'goal',
                },
                {
                    'situation_ar': 'لاعب عرقل زميله بالخطأ داخل منطقة جزاء الخصم والكرة كانت بعيدة عنهم بمسافة 3 امتار .',
                    'situation_en': 'Player accidentally trips teammate inside opponent\'s penalty area',
                    'position': 'none',
                },
                {
                    'situation_ar': 'حارس المرمى استلم الكرة بيديه من ركلة ركنية نفذها لاعب من نفس فريقة .',
                    'situation_en': 'Goalkeeper caught the ball with hands from a corner kick executed by a teammate',
                    'position': 'none',
                },
                {
                    'situation_ar': 'لاعب سدد ركلة حرة مباشرة ودخلت المرمى دون لمس أحد وكان هناك لاعب من نفس فريقه يقف امام حارس المرمى بحوالي مترين .',
                    'situation_en': 'Player scored directly from a free kick while teammate stood in front of goalkeeper',
                    'position': 'goal',
                }
            ]
        },
        # 5: المعالم السياحية - سياحي
        5: {
            'landmarks': [
                {'name': 'البتراء', 'city': 'معان', 'country': 'الأردن', 'image': 'petra.jpg'},
                {'name': 'الكولوسيوم', 'city': 'روما', 'country': 'إيطاليا', 'image': 'colosseum.jpg'},
                {'name': 'المسجد الأقصى (قبة الصخرة)', 'city': 'القدس', 'country': 'فلسطين', 'image': 'jerusalem.jpg'},
                {'name': 'تاج محل', 'city': 'أغرا', 'country': 'الهند', 'image': 'tajmahal.jpg'},
                {'name': 'برج إيفل', 'city': 'باريس', 'country': 'فرنسا', 'image': 'eiffel.jpg'}
            ]
        },
        # 6: بناء الكود الجماعي - تكنولوجي
        6: {
            'description_ar': 'اكتب دالة بلغة Python تحسب المتوسط الحسابي لقائمة من الأرقام، مع التأكد من أن القائمة ليست فارغة.',
            'description_en': 'Write a Python function to calculate the average of a list of numbers, ensuring the list is not empty.',
            'code_structure': [
                'def calculate_average(nums):',
                '    if not nums: return 0',
                '    total = sum(nums)',
                '    avg = total / len(nums)',
                '    return avg'
            ]
        },
        # 7: تحدي السعرات - صحي
        7: {
            'meals': [
                {'name': 'وجبة برجر مزدوج مع بطاطس', 'calories': 950, 'emoji': '🍔'},
                {'name': 'بيتزا كبيرة بالبيبروني', 'calories': 1100, 'emoji': '🍕'},
                {'name': 'باستا بالكريمة والدجاج', 'calories': 850, 'emoji': '🍝'},
                {'name': 'وجبة عائلية دجاج مقلي', 'calories': 1200, 'emoji': '🍗'},
                {'name': 'سلطة خضراء بسيطة', 'calories': 150, 'emoji': '🥗'},
                {'name': 'سمك مشوي مع خضار', 'calories': 450, 'emoji': '🐟'},
                {'name': 'شاورما دجاج (صاروخ)', 'calories': 600, 'emoji': '🥙'},
                {'name': 'أرز مع لحم ضأن', 'calories': 900, 'emoji': '🍚'},
                {'name': 'ستيك مشوي بصلصة الفلفل', 'calories': 750, 'emoji': '🥩'},
                {'name': 'تفاحة خضراء', 'calories': 95, 'emoji': '🍏'}
            ],
            'target_calories': 1800
        }
    }

    return challenges.get(event_id, {})


#  مسارات التطبيق (Routes) 

@app.route('/')
def index():
    """الصفحة الرئيسية: عرض إحصائيات النظام والأحداث المتاحة."""
    language = get_current_language()
    theme = get_current_theme()

    # إحصائيات النظام
    stats = {
        'individuals': count_individuals(),
        'teams': count_teams(),
        'max_individuals': 20,
        'max_teams': 4,
        'events_count': Event.query.count()
    }

    return render_template('index.html',
                           language=language,
                           theme=theme,
                           stats=stats)


@app.route('/register', methods=['GET', 'POST'])
def register():
    """صفحة التسجيل: عرض النموذج أو استقبال البيانات. يدعم إعادة الدخول بنفس الاسم والرقم الجامعي."""
    language = get_current_language()
    theme = get_current_theme()

    # إحصائيات التسجيل
    stats = {
        'individuals': count_individuals(),
        'teams': count_teams(),
        'max_individuals': 20,
        'max_teams': 4
    }

    if request.method == 'POST':
        data = request.form

        participant_type = data.get('participant_type')

        # التحقق من الحدود
        if participant_type == 'individual':
            if not can_register_individual():
                return render_template('register.html',
                                       language=language,
                                       theme=theme,
                                       stats=stats,
                                       error="الحد الأقصى للأفراد (20) قد تم الوصول إليه")
        else:
            if not can_register_team():
                return render_template('register.html',
                                       language=language,
                                       theme=theme,
                                       stats=stats,
                                       error="الحد الأقصى للفرق (4) قد تم الوصول إليه")

        try:
            # تجهيز البيانات حسب نوع المشاركة
            if participant_type == 'individual':
                p_name = data.get('name', '').strip()
                p_student_id = data.get('student_id', '').strip()
                p_team_name = None
            else:
                p_name = data.get('team_name', '').strip()
                p_student_id = data.get('member_id_1', '').strip()
                p_team_name = data.get('team_name', '').strip()

            # التحقق من إعادة الدخول: نفس الاسم ونفس الرقم الجامعي (أو نفس بيانات الفريق)
            if participant_type == 'individual':
                existing = Participant.query.filter_by(
                    participant_type='individual',
                    student_id=p_student_id
                ).first()
                if existing and (existing.name or '').strip() == p_name:
                    session['participant_id'] = existing.id
                    session['participant_name'] = existing.name
                    session['participant_type'] = existing.participant_type
                    return redirect(url_for('events'))
            else:
                member_ids = [data.get(f'member_id_{i}', '').strip() for i in range(1, 6)]
                existing_teams = Participant.query.filter_by(participant_type='team').filter(
                    (Participant.team_name == p_team_name) | (Participant.name == p_team_name)
                ).all()
                for t in existing_teams:
                    members = sorted(t.members, key=lambda m: m.member_order)
                    if [m.student_id for m in members] == member_ids:
                        session['participant_id'] = t.id
                        session['participant_name'] = t.name
                        session['participant_type'] = t.participant_type
                        return redirect(url_for('events'))

            # إنشاء مشارك جديد إذا لم يكن مسجلاً مسبقاً
            participant = Participant(
                name=p_name,
                student_id=p_student_id,
                participant_type=participant_type,
                team_name=p_team_name
            )
            db.session.add(participant)
            db.session.flush()

            # إضافة أعضاء الفريق إذا كان فريقاً
            if participant_type == 'team':
                for i in range(1, 6):
                    member = TeamMember(
                        team_id=participant.id,
                        name=data.get(f'member_name_{i}'),
                        student_id=data.get(f'member_id_{i}'),
                        member_order=i
                    )
                    db.session.add(member)

            db.session.commit()

            # تسجيل الدخول
            session['participant_id'] = participant.id
            session['participant_name'] = participant.name
            session['participant_type'] = participant.participant_type

            return redirect(url_for('events'))

        except Exception as e:
            db.session.rollback()
            return render_template('register.html',
                                   language=language,
                                   theme=theme,
                                   stats=stats,
                                   error=f"خطأ في التسجيل: {str(e)}")

    return render_template('register.html',
                           language=language,
                           theme=theme,
                           stats=stats)


@app.route('/events')
def events():
    """صفحة قائمة الأحداث: تظهر فقط للمشارك المسجل، مع حالة إكمال كل حدث ونقاطه."""
    language = get_current_language()
    theme = get_current_theme()

    if 'participant_id' not in session:
        return redirect(url_for('register'))

    participant_id = session['participant_id']
    participant = Participant.query.get(participant_id)

    # جلب جميع الأحداث المتاحة للمشارك
    all_events = Event.query.all()
    available_events = []

    for event in all_events:
        if event.category in ['both', participant.participant_type]:
            # التحقق من حالة الحدث للمشارك
            score = Score.query.filter_by(
                participant_id=participant_id,
                event_id=event.id
            ).first()

            available_events.append({
                'event': event,
                'completed': score.completed if score else False,
                'score': score.score if score else 0
            })

    participant_score = get_participant_score(participant_id)

    return render_template('events.html',
                           language=language,
                           theme=theme,
                           participant=participant,
                           events=available_events,
                           participant_score=participant_score)


@app.route('/event/<int:event_id>', methods=['GET', 'POST'])
def event_detail(event_id):
    """صفحة تفاصيل حدث محدد: عرض التحدي واستقبال الإجابات وتقييمها وحفظ النقاط."""
    language = get_current_language()
    theme = get_current_theme()

    if 'participant_id' not in session:
        return redirect(url_for('register'))

    participant_id = session['participant_id']
    participant = Participant.query.get(participant_id)

    event = Event.query.get(event_id)
    if not event:
        return redirect(url_for('events'))

    # التحقق من صلاحية الحدث للمشارك
    if event.category not in ['both', participant.participant_type]:
        return redirect(url_for('events'))

    if request.method == 'POST':
        # معالجة الإجابة
        submitted_answer = request.form.get('answer')
        score_earned = evaluate_answer(event_id, submitted_answer, participant_id, request.form)

        # حفظ النتيجة
        existing_score = Score.query.filter_by(
            participant_id=participant_id,
            event_id=event_id
        ).first()

        if existing_score:
            existing_score.score = max(existing_score.score, score_earned)
            existing_score.completed = True
            existing_score.completed_at = datetime.utcnow()
        else:
            new_score = Score(
                participant_id=participant_id,
                event_id=event_id,
                score=score_earned,
                completed=True
            )
            db.session.add(new_score)

        db.session.commit()

        # أقصى نقاط للعرض: حدث فك التشفير (2) للأفراد = 10، غير ذلك من الحدث
        display_max = event.max_score
        if event.id == 2 and participant.participant_type == 'individual':
            display_max = 10

        return render_template('event_result.html',
                               language=language,
                               theme=theme,
                               event=event,
                               participant=participant,
                               score=score_earned,
                               display_max=display_max,
                               total_score=get_participant_score(participant_id))

    # جلب بيانات التحدي
    challenge = get_event_data(event_id, participant_id)

    return render_template('event_detail.html',
                           language=language,
                           theme=theme,
                           event=event,
                           challenge=challenge,
                           participant=participant)


def evaluate_answer(event_id, answer, participant_id, form_data):
    """
    تقييم إجابة المشارك حسب نوع الحدث وحساب النقاط المستحقة.
    يُستدعى عند إرسال نموذج الإجابات من صفحة تفاصيل الحدث.
    """
    score = 0
    participant = Participant.query.get(participant_id)
    if not participant:
        return 0

    # 1: ترتيب مراحل SDLC - أكاديمي
    if event_id == 1:
        correct_count = 0
        for i in range(1, 6):
            # نتحقق من الترتيب المختار لكل مرحلة
            # في النموذج، اسم الحقل هو stage_{id} والقيمة هي الترتيب المختار
            user_order = form_data.get(f'stage_{i}')
            if user_order and int(user_order) == i:  # الـ id يمثل الترتيب الصحيح
                correct_count += 1
        
        if participant.participant_type == 'individual':
            score = correct_count * 5  # 5 نقاط لكل مرحلة (المجموع 25)
        else:
            score = correct_count * 4  # 4 نقاط لكل مرحلة (المجموع 20)

    # 2: فك التشفير العكسي - تكنولوجي
    elif event_id == 2:
        correct_words = ['Python', 'Java', 'Velvet', 'University', 'Programming']
        
        if participant.participant_type == 'individual':
            # الفرد يفك تشفير واحد فقط ويأخذ 10 نقاط
            user_word = form_data.get('word1', '').strip().lower()
            if user_word == correct_words[0].lower():
                score = 10
        else:
            # الفريق يفك 5 كلمات، كل عضو كلمة، 5 نقاط لكل كلمة (المجموع 25)
            correct_count = 0
            for i in range(1, 6):
                user_word = form_data.get(f'word{i}', '').strip().lower()
                if user_word == correct_words[i-1].lower():
                    correct_count += 1
            score = correct_count * 5

    # 3: تحدي اللون الخادع - أفراد 5 نقاط لكل إجابة صحيحة (50 كامل)، فرق 4 نقاط (60 كامل)، عدم الإجابة أو انتهاء الوقت = 0
    elif event_id == 3:
        n_questions = 10 if participant.participant_type == 'individual' else 15
        points_per_correct = 5 if participant.participant_type == 'individual' else 4
        for i in range(1, n_questions + 1):
            ans = form_data.get(f'color_ans_{i}')
            correct_val = form_data.get(f'color_correct_{i}')
            if ans and correct_val and ans.strip() == correct_val.strip():
                score += points_per_correct

    # 4: الحكم الرقمي - رياضي
    elif event_id == 4:
        # 5 سيناريوهات، 5 نقاط لكل إجابة صحيحة
        correct_decisions = ['offside', 'goal', 'none', 'none', 'goal']
        correct_count = 0
        for i in range(1, 6):
            user_decision = form_data.get(f'decision_{i}')
            if user_decision == correct_decisions[i-1]:
                correct_count += 1
        score = correct_count * 5  # المجموع 25

    # 5: المعالم السياحية - الإجابة بصيغة (مدينة : دولة) مثل: القدس : فلسطين
    elif event_id == 5:
        correct_answers = ['معان : الأردن', 'روما : إيطاليا', 'القدس : فلسطين', 'أغرا : الهند', 'باريس : فرنسا']
        def normalize(s):
            s = s.strip().replace(':', ' : ').replace('  ', ' ')
            return ' : '.join(x.strip() for x in s.split(':') if x.strip()) if ':' in s else s.strip()
        correct_count = 0
        for i in range(1, 6):
            user_val = normalize(form_data.get(f'landmark_{i}', ''))
            expected = correct_answers[i - 1]
            if user_val == expected or user_val == expected.replace(' : ', ':'):
                correct_count += 1
            # قبول الإجابة بالمدينة فقط للتوافق مع الإجابات القديمة
            elif user_val in ['معان', 'روما', 'القدس', 'أغرا', 'باريس'] and user_val == expected.split(' : ')[0]:
                correct_count += 1
        score = correct_count * 5  # المجموع 25

    # 6: بناء الكود الجماعي - تكنولوجي
    elif event_id == 6:
        # 5 أسطر، 10 نقاط لكل سطر صحيح
        correct_lines = [
            'def calculate_average(nums):',
            'if not nums: return 0',
            'total = sum(nums)',
            'avg = total / len(nums)',
            'return avg'
        ]
        correct_count = 0
        for i in range(1, 6):
            user_line = form_data.get(f'code_line_{i}', '').strip().replace('    ', '') # إزالة المسافات البادئة للتحقق
            expected_line = correct_lines[i-1].strip()
            if user_line == expected_line:
                correct_count += 1
        score = correct_count * 10  # المجموع 50

    # 7: تحدي السعرات - صحي
    elif event_id == 7:
        # مجموع السعرات يجب أن لا يتجاوز 1800
        total_calories = 0
        for i in range(1, 6):
            meal_cal = form_data.get(f'meal_{i}', type=int, default=0)
            total_calories += meal_cal
        
        if 0 < total_calories <= 1800:
            score = 35
        else:
            score = 0

    return score


@app.route('/leaderboard')
def leaderboard():
    """صفحة المتصدرين: عرض أفضل 3 أفراد و3 فرق وجميع المشاركين مع النقاط."""
    language = get_current_language()
    theme = get_current_theme()

    # جلب جميع المشاركين مع نقاطهم
    all_participants = Participant.query.all()

    individuals = []
    teams = []

    for p in all_participants:
        score_data = get_participant_score(p.id)

        participant_data = {
            'id': p.id,
            'name': p.name,
            'score': score_data['total'],
            'events_completed': score_data['events_completed'],
            'eligible': score_data['eligible']
        }

        if p.participant_type == 'individual':
            individuals.append(participant_data)
        else:
            teams.append(participant_data)

    # ترتيب حسب النقاط (فقط المؤهلين للمركز الأول)
    individuals_sorted = sorted(individuals, key=lambda x: x['score'], reverse=True)
    teams_sorted = sorted(teams, key=lambda x: x['score'], reverse=True)

    # اختيار أفضل 3 مؤهلين
    top_individuals = [p for p in individuals_sorted if p['eligible']][:3]
    top_teams = [p for p in teams_sorted if p['eligible']][:3]

    return render_template('leaderboard.html',
                           language=language,
                           theme=theme,
                           top_individuals=top_individuals,
                           top_teams=top_teams,
                           all_individuals=individuals_sorted,
                           all_teams=teams_sorted)


@app.route('/set_language/<lang>')
def set_language(lang):
    """تغيير اللغة"""
    session['language'] = lang
    return redirect(request.referrer or url_for('index'))


@app.route('/set_theme/<theme>')
def set_theme(theme):
    """تغيير السمة"""
    session['theme'] = theme
    return redirect(request.referrer or url_for('index'))


@app.route('/logout')
def logout():
    """تسجيل الخروج"""
    session.clear()
    return redirect(url_for('index'))


#  إنشاء قاعدة البيانات والبيانات الأولية 

def init_db():
    """تهيئة جداول قاعدة البيانات وإدراج الأحداث الافتراضية إذا لم تكن موجودة."""
    with app.app_context():
        db.create_all()

        # إضافة الأحداث إذا لم تكن موجودة
        if Event.query.count() == 0:
            events = [
                Event(
                    id=1,
                    name_ar='ترتيب مراحل SDLC',
                    name_en='SDLC Stages Order',
                    description_ar='رتب مراحل دورة حياة تطوير البرمجيات (SDLC) بشكل صحيح. (أفراد: 25 نقطة، فرق: 20 نقطة)',
                    description_en='Arrange the Software Development Life Cycle (SDLC) stages correctly. (Individual: 25 pts, Team: 20 pts)',
                    category='both',
                    max_score=25,
                    icon='fas fa-code-branch'
                ),
                Event(
                    id=2,
                    name_ar='فك التشفير العكسي',
                    name_en='Reverse Decryption',
                    description_ar='فك تشفير الكلمات بشكل صحيح. (أفراد: 10 نقاط، فرق: 25 نقطة)',
                    description_en='Decrypt the words correctly. (Individual: 10 pts, Team: 25 pts)',
                    category='both',
                    max_score=25,
                    icon='fas fa-key'
                ),
                Event(
                    id=3,
                    name_ar='تحدي اللون الخادع',
                    name_en='Color Illusion Challenge',
                    description_ar='اختر المربع الذي مكتوب فيه اللون المطلوب خلال 5 ثوانٍ. (أفراد: 50 نقطة، فرق: 60 نقطة)',
                    description_en='Choose the square with the required color written in 5 seconds. (Individual: 50 pts, Team: 60 pts)',
                    category='both',
                    max_score=60,
                    icon='fas fa-palette'
                ),
                Event(
                    id=4,
                    name_ar='الحكم الرقمي',
                    name_en='Digital Judge',
                    description_ar='اتخذ القرارات الصحيحة في 5 سيناريوهات رياضية صعبة. (25 نقطة)',
                    description_en='Make correct decisions in 5 hard sports scenarios. (25 pts)',
                    category='individual',
                    max_score=25,
                    icon='fas fa-whistle'
                ),
                Event(
                    id=5,
                    name_ar='المعالم السياحية',
                    name_en='Tourist Landmarks',
                    description_ar='اربط كل معلم سياحي بمدينته الصحيحة. (25 نقطة)',
                    description_en='Match each tourist landmark with its correct city. (25 pts)',
                    category='individual',
                    max_score=25,
                    icon='fas fa-landmark'
                ),
                Event(
                    id=6,
                    name_ar='بناء الكود الجماعي',
                    name_en='Team Code Building',
                    description_ar='تعاون مع فريقك لكتابة الكود المطلوب سطراً بسطر. (50 نقطة)',
                    description_en='Collaborate with your team to write the required code line by line. (50 pts)',
                    category='team',
                    max_score=50,
                    icon='fas fa-code'
                ),
                Event(
                    id=7,
                    name_ar='تحدي السعرات الحرارية',
                    name_en='Calorie Challenge',
                    description_ar='اختر وجبات لفريقك لا تتجاوز 1800 سعرة. (35 نقطة)',
                    description_en='Choose meals for your team not exceeding 1800 calories. (35 pts)',
                    category='team',
                    max_score=35,
                    icon='fas fa-apple-alt'
                )
            ]

            for event in events:
                db.session.add(event)

            db.session.commit()
            print("[OK] Events added successfully.")
        else:
            # تحديث حدث تحدي اللون الخادع (رقم 3) إذا كان قديماً (رادار المسافات)
            ev3 = db.session.get(Event, 3)
            if ev3 and ('رادار' in (ev3.name_ar or '') or 'Proximity' in (ev3.name_en or '')):
                ev3.name_ar = 'تحدي اللون الخادع'
                ev3.name_en = 'Color Illusion Challenge'
                ev3.description_ar = 'اختر المربع الذي مكتوب فيه اللون المطلوب خلال 5 ثوانٍ. (أفراد: 50 نقطة، فرق: 60 نقطة)'
                ev3.description_en = 'Choose the square with the required color written in 5 seconds. (Individual: 50 pts, Team: 60 pts)'
                ev3.max_score = 60
                ev3.icon = 'fas fa-palette'
                db.session.commit()
                print("[OK] Event 3 updated to Color Illusion Challenge.")


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
