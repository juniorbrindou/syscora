import os
import re
import glob
import unicodedata

def generate_const_name(text):
    # Remove accents
    text = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    text = re.sub(r'[^A-Za-z0-9]', '_', text.upper())
    text = re.sub(r'_+', '_', text).strip('_')
    words = text.split('_')
    return '_'.join(words[:8])

def main():
    router_files = glob.glob('router_*.py')
    
    new_errors = {}
    new_success = {}

    for filepath in router_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content
        
        # Match detail="..."
        detail_matches_double = list(re.finditer(r'(?<!f)detail="([^"{]+)"', content))
        detail_matches_single = list(re.finditer(r"(?<!f)detail='([^'{]+)'", content))
        for m in detail_matches_double + detail_matches_single:
            original_string = m.group(0)
            text = m.group(1)
            if len(text) < 5 or "{" in text: continue
            
            const_name = generate_const_name(text)
            if const_name in new_errors and new_errors[const_name] != text:
                const_name = const_name + "_2"
                
            new_errors[const_name] = text
            content = content.replace(original_string, f'detail=ErrorMsg.{const_name}')

        # Match message="..." for ApiResponse
        message_matches_double = list(re.finditer(r'(?<!f)message="([^"{]+)"', content))
        message_matches_single = list(re.finditer(r"(?<!f)message='([^'{]+)'", content))
        for m in message_matches_double + message_matches_single:
            original_string = m.group(0)
            text = m.group(1)
            if len(text) < 5 or "{" in text: continue
            
            const_name = generate_const_name(text)
            if const_name in new_success and new_success[const_name] != text:
                const_name = const_name + "_2"
                
            new_success[const_name] = text
            content = content.replace(original_string, f'message=SuccessMsg.{const_name}')

        if content != original_content:
            # Check if import exists
            if 'from messages import' not in content:
                # find first from/import
                match = re.search(r'^(import |from )', content, re.MULTILINE)
                if match:
                    import_idx = match.start()
                    content = content[:import_idx] + 'from messages import ErrorMsg, SuccessMsg\n' + content[import_idx:]
                else:
                    content = 'from messages import ErrorMsg, SuccessMsg\n' + content
            else:
                # Ensure both are imported
                content = re.sub(r'from messages import .*', 'from messages import ErrorMsg, SuccessMsg', content)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

    print("Refactoring applied to routers.")
    
    # Update messages.py
    messages_path = 'messages.py'
    with open(messages_path, 'r', encoding='utf-8') as f:
        messages_content = f.read()

    # Find the positions of class ErrorMsg and class SuccessMsg
    error_idx = messages_content.find('class ErrorMsg:')
    success_idx = messages_content.find('class SuccessMsg:')
    
    if error_idx == -1 or success_idx == -1:
        print("Could not find classes in messages.py")
        return

    # Extract existing constants to avoid duplicates
    existing_consts = set(re.findall(r'    ([A-Z0-9_]+) = ', messages_content))
    
    error_lines = ["\n    # Auto-generated Errors"]
    for k, v in new_errors.items():
        if k not in existing_consts:
            error_lines.append(f'    {k} = "{v}"')
            existing_consts.add(k)
            
    success_lines = ["\n    # Auto-generated Success"]
    for k, v in new_success.items():
        if k not in existing_consts:
            success_lines.append(f'    {k} = "{v}"')
            existing_consts.add(k)

    # Reconstruct the file
    new_messages_content = (
        messages_content[:success_idx] + 
        '\n'.join(error_lines) + '\n\n\n' + 
        messages_content[success_idx:] + 
        '\n'.join(success_lines) + '\n'
    )

    with open(messages_path, 'w', encoding='utf-8') as f:
        f.write(new_messages_content)
        
    print("messages.py updated.")

if __name__ == '__main__':
    main()
