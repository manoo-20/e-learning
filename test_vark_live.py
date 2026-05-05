
import requests
import time
import json

BASE_URL = 'http://localhost:5000/api'

def test_vark_inference():
    print("1. Creating a fresh test user...")
    # Using a unique name to avoid conflicts
    unique_id = int(time.time())
    user_data = {
        'username': f'vark_test_{unique_id}',
        'email': f'vark_{unique_id}@test.com',
        'password': 'password123'
    }
    
    # Register/Login
    session = requests.Session()
    reg_res = session.post(f'{BASE_URL}/auth/register', json=user_data)
    if reg_res.status_code != 201:
        # Try login if exists (unlikely with timestamp but good practice)
        session.post(f'{BASE_URL}/auth/login', json=user_data)
    
    user_id = session.get(f'{BASE_URL}/auth/me').json()['id']
    print(f"   User created/logged in with ID: {user_id}")

    print("\n2. Checking initial learning style (should be empty/default)...")
    style_res = session.get(f'{BASE_URL}/analytics/learning-style/{user_id}')
    initial_style = style_res.json()
    print(f"   Initial Style: {initial_style.get('dominant_style')}")
    print(f"   Data Points: {initial_style.get('data_points')}")
    print(f"   Visual Score: {initial_style.get('visual_score')}")

    print("\n3. Simulating VISUAL behavior (watching videos)...")
    # Simulate watching a video (high visual weight)
    for i in range(5):
        interaction = {
            'user_id': user_id,
            'interaction_type': 'VIDEO_WATCH', # Weights: Visual=3
            'resource_type': 'VIDEO',
            'resource_id': 101,
            'duration': 300, # 5 minutes
            'metadata': {'title': 'Intro to Visuals'}
        }
        session.post(f'{BASE_URL}/analytics/track', json=interaction)
        print(f"   Tracked VIDEO_WATCH interaction {i+1}/5")
        # Small delay to ensure DB commit order (optional but safe)
        time.sleep(0.1)

    print("\n4. Checking learning style again...")
    # Force inference (though track endpoint does it automatically usually)
    session.post(f'{BASE_URL}/analytics/infer-style/{user_id}')
    
    style_res = session.get(f'{BASE_URL}/analytics/learning-style/{user_id}')
    new_style = style_res.json()
    
    print(f"   New Style: {new_style.get('dominant_style')}")
    print(f"   Data Points: {new_style.get('data_points')}")
    print(f"   Visual Score: {new_style.get('visual_score')}")
    print(f"   Auditory Score: {new_style.get('auditory_score')}")

    if new_style.get('visual_score') > new_style.get('reading_writing_score'):
        print("\n✅ SUCCESS: Visual score increased significantly!")
    else:
        print("\n❌ FAILURE: Visual score did not dominate.")

if __name__ == "__main__":
    try:
        test_vark_inference()
    except Exception as e:
        print(f"\n❌ Error running test: {e}")
        print("Make sure the server is running on localhost:5000")
